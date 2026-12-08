#!/usr/bin/env python3
"""A Funciton interpreter in Python.

Port of the parser and the evaluation semantics of the official C# interpreter
(https://codeberg.org/Timwi/Funciton, MIT licence, by Timwi):

  * boxes, T-junctions, crosses and loose ends are found exactly as in
    FuncitonLanguage.cs; edge directions are deduced as in UnparsedNode.cs;
  * the expression graph is built like UnparsedDeclaration.walk();
  * evaluation is lazy (call-by-need) with NAND short-circuiting on its first
    operand, function inputs passed as thunks, and lambdas as closures that
    are identified by non-zero integers.

Usage:  python3 funciton.py [-s<string>|-i<int>] file-or-dir [file-or-dir ...]
A directory argument loads every *.fnc file in it (e.g. the bundled lib/).
Without -s/-i, the stdin box reads all of standard input.
"""
import os
import re
import sys
import threading

NONE, SINGLE, DOUBLE = 0, 1, 2
UP, RIGHT, DOWN, LEFT = 0, 1, 2, 3


def opposite(d):
    return (d + 2) % 4


def _tbl(single, double):
    t = {}
    for c in single:
        t[c] = SINGLE
    for c in double:
        t[c] = DOUBLE
    return t


_TOP = _tbl("│└┘├┤┴╛╘╡╧┼╞╪", "║╚╝╠╣╩╜╙╢╨╬╟╫")
_LEFT = _tbl("─┐┘┤┬┴╜╖╢╨╥╫┼", "═╗╝╣╦╩╛╕╡╧╤╪╬")
_RIGHT = _tbl("─└┌├┬┴╓╙╨╟╥╫┼", "═╚╔╠╦╩╒╘╧╞╤╪╬")
_BOTTOM = _tbl("│┌┐├┤┬╒╕╡╞╤╪┼", "║╔╗╠╣╦╓╖╢╟╥╫╬")
_ANY = set("─│┌┐└┘├┤┬┴┼═║╒╓╔╕╖╗╘╙╚╛╜╝╞╟╠╡╢╣╤╥╦╧╨╩╪╫╬")


class FuncitonError(Exception):
    pass


class ParseError(FuncitonError):
    def __init__(self, msg, x=None, y=None, f=None):
        loc = f or ""
        if y is not None:
            loc += f"({y + 1}" + (f",{x + 1})" if x is not None else ")")
        super().__init__(f"{loc}: Error: {msg}" if loc else f"Error: {msg}")


class Source:
    def __init__(self, text, filename):
        self.lines = [list(l) for l in text.replace("\r", "").split("\n")]
        self.file = filename

    def ch(self, x, y):
        if 0 <= y < len(self.lines) and 0 <= x < len(self.lines[y]):
            return self.lines[y][x]
        return None

    def top(self, x, y):
        return _TOP.get(self.ch(x, y), NONE)

    def left(self, x, y):
        return _LEFT.get(self.ch(x, y), NONE)

    def right(self, x, y):
        return _RIGHT.get(self.ch(x, y), NONE)

    def bottom(self, x, y):
        return _BOTTOM.get(self.ch(x, y), NONE)

    def line(self, d, x, y):
        return (self.top, self.right, self.bottom, self.left)[d](x, y)

    def width(self, y):
        return len(self.lines[y]) if 0 <= y < len(self.lines) else 0

    def line_shape(self, x, y, d, minx, miny, maxx, maxy):
        """Port of SourceAsChars.GetLineShape (used for the private marker)."""
        arrows = {(UP, SINGLE): "↑", (DOWN, SINGLE): "↓", (LEFT, SINGLE): "←", (RIGHT, SINGLE): "→",
                  (UP, DOUBLE): "⇑", (DOWN, DOUBLE): "⇓", (LEFT, DOUBLE): "⇐", (RIGHT, DOUBLE): "⇒"}
        ret = arrows.get((d, self.line(d, x, y)), "")
        while True:
            x += (0, 1, 0, -1)[d]
            y += (-1, 0, 1, 0)[d]
            arr = [self.top(x, y) if minx < x < maxx and y > miny else NONE,
                   self.right(x, y) if x < maxx and miny < y < maxy else NONE,
                   self.bottom(x, y) if minx < x < maxx and y < maxy else NONE,
                   self.left(x, y) if x > minx and miny < y < maxy else NONE]
            count = sum(1 for a in arr if a != NONE)
            if count == 1:
                return ret
            if count != 2:
                return None
            if d != DOWN and arr[0]:
                d = UP
            elif d != LEFT and arr[1]:
                d = RIGHT
            elif d != UP and arr[2]:
                d = DOWN
            elif d != RIGHT and arr[3]:
                d = LEFT
            ret += arrows[(d, arr[d])]


# ---------------------------------------------------------------- parse nodes

DECL, CALL, LITERAL, COMMENT, LAMEXPR, LAMINV, TJ, CROSS, END = (
    "Declaration", "Call", "Literal", "Comment", "LambdaExpression", "LambdaInvocation",
    "TJunction", "CrossJunction", "End")


class UNode:
    def __init__(self, x, y, w, h, t):
        self.x, self.y, self.w, self.h, self.type = x, y, w, h, t
        self.edges = None
        self.conns = None
        self._content = None

    def content(self, src):
        if self._content is None:
            self._content = "\n".join(
                "".join(src.lines[i][self.x + 1:self.x + self.w]).strip()
                for i in range(self.y + 1, self.y + self.h))
        return self._content

    def contains(self, x, y):
        return self.x <= x <= self.x + self.w and self.y <= y <= self.y + self.h


class Edge:
    __slots__ = ("start", "dstart", "end", "dend", "sx", "sy", "ex", "ey")

    def __init__(self, start, dstart, end, dend, sx, sy, ex, ey):
        self.start, self.dstart, self.end, self.dend = start, dstart, end, dend
        self.sx, self.sy, self.ex, self.ey = sx, sy, ex, ey

    def flip(self):
        self.start, self.end = self.end, self.start
        self.dstart, self.dend = self.dend, self.dstart
        self.sx, self.ex = self.ex, self.sx
        self.sy, self.ey = self.ey, self.sy


class UEdge:  # unfinished edge
    __slots__ = ("start", "dstart", "going", "sx", "sy", "ex", "ey")

    def __init__(self, start, d, x, y):
        self.start, self.dstart, self.going = start, d, d
        self.sx = self.ex = x
        self.sy = self.ey = y


I, O, N = "Input", "Output", None
CONN_4 = [[I, O, O, I]]                      # cross, lambda expression/invocation
CONN_TJ = [[I, O, N, O], [O, I, N, I]]       # splitter, NAND
CONN_END = [[I, N, N, N]]


# ---------------------------------------------------------- expression nodes

class X:
    """Expression node; `deps` = lambda parameters it depends on."""
    deps = frozenset()


class Lit(X):
    def __init__(self, v):
        self.v = v


class StdIn(X):
    pass


class Inp(X):
    def __init__(self, pos):
        self.pos = pos


class Nand(X):
    def __init__(self, l, r):
        self.l, self.r = l, r


class Lt(X):
    def __init__(self, l, r):
        self.l, self.r = l, r


class Shl(X):
    def __init__(self, l, r):
        self.l, self.r = l, r


class CallX:
    def __init__(self, func, inputs):
        self.func, self.inputs = func, inputs


class CallOut(X):
    def __init__(self, call, pos):
        self.call, self.pos = call, pos


class LamParam(X):
    pass


class LamExpr(X):
    def __init__(self):
        self.r1 = self.r2 = self.param = None


class Invocation:
    def __init__(self, arg, getter):
        self.arg, self.getter = arg, getter


class LamOut(X):
    def __init__(self, inv, pos):
        self.inv, self.pos = inv, pos


class Function:
    def __init__(self, name):
        self.name = name
        self.outputs = [None] * 4


# ------------------------------------------------------------------- parsing

class Declaration:
    """A connected group of nodes: a function (has a declaration box) or the program."""

    def __init__(self, nodes, edges, src):
        self.nodes, self.edges, self.src = nodes, edges, src
        self.decl_node = None
        self.name = ""
        self.private = False

    def init_function(self):
        src = self.src
        decls = [n for n in self.nodes if n.type == DECL]
        if len(decls) > 1:
            raise ParseError("Cannot have more than one declaration box connected with each other.", decls[1].x, decls[1].y, src.file)
        d = self.decl_node = decls[0]
        if d.h != 2:
            raise ParseError("Declaration box must have exactly one line of content.", d.x, d.y, src.file)
        for n in self.nodes:
            if n.type == CALL and n.h != 2:
                raise ParseError("Call box must have exactly one line of content.", n.x, n.y, src.file)
        row = src.lines[d.y + 1]
        self.name = "".join(row[d.x + 1:d.x + d.w]).strip()
        if not self.name:
            raise ParseError("Function name missing.", d.x, d.y, src.file)
        marker = 0
        lft = src.right(d.x, d.y + 1)
        if lft == DOUBLE:
            raise ParseError("Unrecognized marker.", d.x, d.y + 1, src.file)
        if lft == SINGLE:
            shape = src.line_shape(d.x, d.y + 1, RIGHT, d.x, d.y, d.x + d.w, d.y + d.h)
            if shape not in ("→↑", "→↓"):
                raise ParseError("Unrecognized marker.", d.x, d.y + 1, src.file)
            self.private = True
            self.name = "".join(row[d.x + 2:d.x + d.w]).strip()
            marker = 1 if shape == "→↑" else 3
        rgt = src.left(d.x + d.w, d.y + 1)
        if rgt == DOUBLE:
            raise ParseError("Unrecognized marker.", d.x + d.w, d.y + 1, src.file)
        if rgt == SINGLE:
            shape = src.line_shape(d.x + d.w, d.y + 1, LEFT, d.x, d.y, d.x + d.w, d.y + d.h)
            if shape not in ("←↑", "←↓"):
                raise ParseError("Unrecognized marker.", d.x + d.w, d.y + 1, src.file)
            if self.private:
                raise ParseError("Duplicate private marker.", d.x + d.w, d.y + 1, src.file)
            self.private = True
            self.name = "".join(row[d.x + 1:d.x + d.w - 1]).strip()
            marker = 2 if shape == "←↑" else 4
        for i in range(d.x + 1, d.x + d.w):
            if not ((i == d.x + 1 and marker == 1) or (i == d.x + d.w - 1 and marker == 2)):
                if src.bottom(i, d.y) != NONE:
                    raise ParseError("Unrecognized marker.", i, d.y, src.file)
            if not ((i == d.x + 1 and marker == 3) or (i == d.x + d.w - 1 and marker == 4)):
                if src.top(i, d.y + d.h) != NONE:
                    raise ParseError("Unrecognized marker.", i, d.y + d.h, src.file)

    def connectors(self):
        c = [N] * 4
        for e in self.edges:
            for node, d in ((e.start, e.dstart), (e.end, e.dend)):
                if node.type == END or (self.decl_node is not None and node is self.decl_node):
                    if c[d] is not N:
                        raise ParseError(f"Duplicate connector: ‘{d}’ is already an ‘{c[d]}’.", e.sx, e.sy, self.src.file)
                    c[d] = O if node.type == END else I
        return c

    # -- deduction of edge directions (UnparsedNode.Deduce) --

    def _deduce_given(self, node, edges, known, expected, confs, isCorrect, isFlipped, err1, err2):
        src = self.src
        if sum(1 for e in edges if e is not None) != expected:
            raise ParseError(err1, node.x, node.y, src.file)
        result = []
        for conn in confs:
            for rot in range(4):
                re_ = edges[rot:] + edges[:rot]
                rk = known[rot:] + known[:rot]
                if all((re_[i] is None and conn[i] is N) or
                       (not rk[i] and conn[i] is not N) or
                       (rk[i] and re_[i].start is node and conn[i] == O) or
                       (rk[i] and re_[i].end is node and conn[i] == I) for i in range(4)):
                    result.append((re_, conn, rot))
        if not result:
            raise ParseError(err2, node.x, node.y, src.file)
        any_ded = any_und = False
        for i, e in enumerate(edges):
            if e is None or known[i]:
                continue
            cs = [r[1][(i + 4 - r[2]) % 4] for r in result]
            if all(c == cs[0] for c in cs):
                any_ded = True
                if e.start is node and e.dstart == i:
                    (isCorrect if cs[0] == O else isFlipped)(e)
                elif e.end is node and e.dend == i:
                    (isCorrect if cs[0] == I else isFlipped)(e)
            else:
                any_und = True
        node.edges, node.conns = result[0][0], result[0][1]
        return "some" if (any_und and any_ded) else "none" if any_und else "all"

    def _deduce(self, node, edges, known, isCorrect, isFlipped, ctx):
        t = node.type
        if t in (DECL, LITERAL):
            for e in edges:
                if e is not None and e.start is node:
                    isCorrect(e)
                if e is not None and e.end is node:
                    isFlipped(e)
            node.edges = edges
            node.conns = [N if e is None else O for e in edges]
            return "all"
        if t == CALL:
            decl = ctx.lookup(node, self.src)
            fc = decl.connectors()
            name = node.content(self.src)
            return self._deduce_given(node, edges, known, sum(1 for c in fc if c is not N), [fc], isCorrect, isFlipped,
                                      f"Incorrect number of connectors to call to function: {name}",
                                      f"Incorrect orientation of connectors to call to function: {name}")
        if t == TJ:
            return self._deduce_given(node, edges, known, 3, CONN_TJ, isCorrect, isFlipped,
                                      "Incorrect number of connectors to T junction.", "Incorrect orientation of connectors to T junction.")
        if t == CROSS:
            return self._deduce_given(node, edges, known, 4, CONN_4, isCorrect, isFlipped,
                                      "Incorrect number of connectors to cross junction.", "Incorrect orientation of connectors to cross junction.")
        if t == LAMEXPR:
            return self._deduce_given(node, edges, known, 4, CONN_4, isCorrect, isFlipped,
                                      "Lambda expressions must have four connectors.",
                                      "Lambda expressions must have two adjacent inputs and two adjacent outputs.")
        if t == LAMINV:
            return self._deduce_given(node, edges, known, 4, CONN_4, isCorrect, isFlipped,
                                      "Lambda invocations must have four connectors.",
                                      "Lambda invocations must have two adjacent inputs and two adjacent outputs.")
        if t == END:
            return self._deduce_given(node, edges, known, 1, CONN_END, isCorrect, isFlipped,
                                      "Incorrect number of connectors to end node.", "Incorrect orientation of connectors to end node.")
        raise ParseError(f"internal error: unrecognized node type {t}", node.x, node.y, self.src.file)

    def parse(self, ctx):
        if self in ctx.parsed:
            return ctx.parsed[self]
        src = self.src
        processed = set()

        def isCorrect(e):
            processed.add(e)

        def isFlipped(e):
            if e in processed:
                raise ParseError("Program is ambiguous: cannot determine the direction of this edge.", e.sx, e.sy, src.file)
            e.flip()
            processed.add(e)

        by_node = {}
        for e in self.edges:
            by_node.setdefault(id(e.start), []).append(e)
            if e.end is not e.start:
                by_node.setdefault(id(e.end), []).append(e)

        queue = list(self.nodes)
        enqueued = 0
        while queue:
            node = queue.pop(0)
            mine = by_node.get(id(node), [])
            edges = []
            for d in range(4):
                found = [e for e in mine if (e.start is node and e.dstart == d) or (e.end is node and e.dend == d)]
                edges.append(found[0] if found else None)
            known = [e is not None and e in processed for e in edges]
            ded = self._deduce(node, edges, known, isCorrect, isFlipped, ctx)
            if ded == "none":
                queue.append(node)
                enqueued += 1
                if enqueued == len(queue):
                    raise ParseError(f"Program is ambiguous: cannot determine the direction of all the edges in "
                                     f"{'function ' + self.name if self.name else 'the main program'}.", node.x, node.y, src.file)
            else:
                if ded == "some":
                    queue.append(node)
                enqueued = 0

        func = Function(self.name)
        ctx.parsed[self] = func
        self._func = func
        self._edges_done = {}
        self._calls = {}
        self._lams = {}
        self._params = {}
        self._ctx = ctx
        for node in self.nodes:
            if node.type == END:
                e = node.edges[0]
                func.outputs[e.dend] = self._walk(e)
        return func

    def _walk(self, edge):
        src = self.src
        done = self._edges_done
        if edge in done:
            r = done[edge]
            if r is None:
                raise ParseError(f"The {'function ' + self.name if self.name else 'main program'} has a cycle in it.", edge.ex, edge.ey, src.file)
            return r
        done[edge] = None
        node = edge.start
        outpos = next(i for i in range(4) if node.edges[i] is edge and node.conns[i] == O)
        t = node.type
        if t == TJ:
            if node.conns[0] == O:  # NAND: "left" (index 3) is evaluated first
                res = Nand(self._walk(node.edges[3]), self._walk(node.edges[1]))
            else:  # splitter
                if node.edges[0] is edge:
                    raise ParseError("This splitter is connected to itself.", node.x, node.y, src.file)
                res = self._walk(node.edges[0])
        elif t == CROSS:
            a = self._walk(node.edges[0])
            b = self._walk(node.edges[3])
            res = Lt(a, b) if node.edges[1] is edge else Shl(a, b)
        elif t == DECL:
            res = Inp(edge.dstart)
        elif t == CALL:
            decl = self._ctx.lookup(node, src)
            func = decl.parse(self._ctx)
            o = func.outputs[outpos]
            if isinstance(o, Inp):  # no-op function (e.g. the cross-nop ·)
                res = self._walk(node.edges[o.pos])
            else:
                if node not in self._calls:
                    inputs = [self._walk(node.edges[i]) if node.conns[i] == I else None for i in range(4)]
                    self._calls[node] = CallX(func, inputs)
                res = CallOut(self._calls[node], outpos)
        elif t == LITERAL:
            content = re.sub(r"\s*\n\s*", "", node.content(src)).strip().replace("−", "-")
            if not content:
                res = StdIn()
            elif re.fullmatch(r"[+-]?\d+", content):
                res = Lit(int(content))
            else:
                raise ParseError("Literal does not represent a valid integer.", node.x, node.y, src.file)
        elif t == LAMINV:
            if node.content(src).strip():
                raise ParseError("Lambda invocation boxes must be empty.", node.x, node.y, src.file)
            if node not in self._lams:
                getter = self._walk(node.edges[0])
                arg = self._walk(node.edges[3])
                self._lams[node] = Invocation(arg, getter)
            res = LamOut(self._lams[node], outpos)
        elif t == LAMEXPR:
            if node.content(src).strip():
                raise ParseError("Lambda expression boxes must be empty.", node.x, node.y, src.file)
            if outpos == 1:  # parameter
                if node not in self._params:
                    self._params[node] = LamParam()
                res = self._params[node]
            elif outpos == 2:  # the lambda itself
                lam = LamExpr()
                done[edge] = lam  # lambdas may refer to themselves
                lam.r1 = self._walk(node.edges[0])
                lam.r2 = self._walk(node.edges[3])
                lam.param = self._params.get(node)
                return lam
            else:
                raise ParseError("internal error parsing a lambda expression.", node.x, node.y, src.file)
        else:
            raise ParseError("The parser encountered an internal error.", node.x, node.y, src.file)
        done[edge] = res
        return res


class Context:
    def __init__(self):
        self.public = {}
        self.private_by_call = {}
        self.parsed = {}

    def lookup(self, node, src):
        d = self.private_by_call.get(node) or self.public.get(node.content(src))
        if d is None:
            raise ParseError(f"Call to undefined function: {node.content(src)}", node.x, node.y, src.file)
        return d


def parse_file(text, filename, ctx):
    """Returns the program Declaration in this file, or None."""
    src = Source(text, filename)
    L = src.lines
    nodes, unfinished = [], []

    # --- boxes
    for y in range(len(L)):
        for x in range(len(L[y])):
            if src.top(x, y) or src.left(x, y) or not src.right(x, y) or not src.bottom(x, y):
                continue
            top = src.right(x, y)
            i = x + 1
            while i < src.width(y) and src.left(i, y) == top and src.right(i, y) == top:
                i += 1
            if i == src.width(y) or src.left(i, y) != top or not src.bottom(i, y) or src.top(i, y) or src.right(i, y):
                continue
            w = i - x
            left = src.bottom(x, y)
            j = y + 1
            while j < len(L) and src.top(x, j) == left and src.bottom(x, j) == left:
                j += 1
            if j == len(L) or src.top(x, j) != left or not src.right(x, j) or src.left(x, j) or src.bottom(x, j):
                continue
            h = j - y
            bottom = src.right(x, y + h)
            i = x + 1
            while i < src.width(y + h) and src.left(i, y + h) == bottom and src.right(i, y + h) == bottom:
                i += 1
            if i == src.width(y + h) or src.left(i, y + h) != bottom or not src.top(i, y + h) or src.bottom(i, y + h) or src.right(i, y + h):
                continue
            if i - x != w:
                continue
            right = src.bottom(x + w, y)
            j = y + 1
            while j < len(L) and src.top(x + w, j) == right and src.bottom(x + w, j) == right:
                j += 1
            if j == len(L) or src.top(x + w, j) != right or not src.left(x + w, j) or src.right(x + w, j) or src.bottom(x + w, j):
                continue
            if j - y != h:
                continue
            kinds = [left, top, right, bottom]
            nd = kinds.count(DOUBLE)
            if nd == 0:
                continue  # a NAND square, not a box
            t = {1: LAMINV, 3: LAMEXPR, 4: LITERAL}.get(nd)
            if nd == 2:
                t = DECL if (kinds[0] != kinds[1] and kinds[1] != kinds[2]) else CALL
            box = UNode(x, y, w, h, t)
            out = []
            te = be = le = re_ = None
            for i in range(x + 1, x + w):
                if src.top(i, y) == DOUBLE:
                    raise ParseError("Box has outgoing double edge.", i, y, filename)
                if src.top(i, y) == SINGLE:
                    if te:
                        raise ParseError("Box has duplicate outgoing edge along the top.", i, y, filename)
                    te = UEdge(box, UP, i, y)
                if src.bottom(i, y + h) == DOUBLE:
                    raise ParseError("Box has outgoing double edge.", i, y + h, filename)
                if src.bottom(i, y + h) == SINGLE:
                    if be:
                        raise ParseError("Box has duplicate outgoing edge along the bottom.", i, y + h, filename)
                    be = UEdge(box, DOWN, i, y + h)
            for j in range(y + 1, y + h):
                if src.left(x, j) == DOUBLE:
                    raise ParseError("Box has outgoing double edge.", x, j, filename)
                if src.left(x, j) == SINGLE:
                    if le:
                        raise ParseError("Box has duplicate outgoing edge along the left.", x, j, filename)
                    le = UEdge(box, LEFT, x, j)
                if src.right(x + w, j) == DOUBLE:
                    raise ParseError("Box has outgoing double edge.", x + w, j, filename)
                if src.right(x + w, j) == SINGLE:
                    if re_:
                        raise ParseError("Box has duplicate outgoing edge along the right.", x + w, j, filename)
                    re_ = UEdge(box, RIGHT, x + w, j)
            out = [e for e in (te, re_, be, le) if e]
            if not out:
                if t != LITERAL:
                    raise ParseError("Box without outgoing edges not allowed unless it has only double-lined edges (making it a comment).", x, y, filename)
                for yy in range(y, y + h + 1):  # a comment: blot it out
                    for xx in range(x, x + w + 1):
                        L[yy][xx] = " "
            else:
                nodes.append(box)
                unfinished.extend(out)

    boxes = list(nodes)

    def in_box(x, y):
        return any(b.contains(x, y) for b in boxes)

    # --- junctions
    for y in range(len(L)):
        for x in range(len(L[y])):
            c = L[y][x]
            if c == " " or in_box(x, y):
                continue
            if c not in _ANY or DOUBLE in (src.top(x, y), src.left(x, y), src.bottom(x, y), src.right(x, y)):
                raise ParseError(f"Stray character: {c} (U+{ord(c):04X})", x, y, filename)
            if src.right(x, y) and src.left(x + 1, y) and src.right(x, y) != src.left(x + 1, y):
                raise ParseError("Single line cannot suddenly switch to double line.", x + 1, y, filename)
            if src.bottom(x, y) and src.top(x, y + 1) and src.bottom(x, y) != src.top(x, y + 1):
                raise ParseError("Single line cannot suddenly switch to double line.", x, y + 1, filename)
            singles = [src.line(d, x, y) == SINGLE for d in range(4)]
            n = sum(singles)
            if n < 3:
                continue
            node = UNode(x, y, 0, 0, CROSS if n == 4 else TJ)
            nodes.append(node)
            for d in range(4):
                if singles[d]:
                    unfinished.append(UEdge(node, d, x, y))

    # --- trace edges
    visited = set()
    edges = []
    waiting = {}
    for ue in unfinished:
        waiting.setdefault((ue.ex, ue.ey, ue.going), []).append(ue)
    pending = list(unfinished)
    gone = set()
    for ue in pending:
        if id(ue) in gone:
            continue
        waiting[(ue.ex, ue.ey, ue.going)].remove(ue)
        while True:
            x, y = ue.ex, ue.ey
            g = ue.going
            if g == UP:
                y -= 1; conn = src.bottom(x, y)
            elif g == LEFT:
                x -= 1; conn = src.right(x, y)
            elif g == DOWN:
                y += 1; conn = src.top(x, y)
            else:
                x += 1; conn = src.left(x, y)
            visited.add((x, y))
            if conn == NONE:
                end = UNode(ue.ex, ue.ey, 0, 0, END)
                edges.append(Edge(ue.start, ue.dstart, end, opposite(g), ue.sx, ue.sy, ue.ex, ue.ey))
                nodes.append(end)
                break
            if conn == DOUBLE:
                raise ParseError("Unexpected double line.", x, y, filename)
            others = waiting.get((x, y, opposite(g)))
            if others:
                other = others.pop(0)
                gone.add(id(other))
                edges.append(Edge(ue.start, ue.dstart, other.start, other.dstart, ue.sx, ue.sy, x, y))
                break
            if g != DOWN and src.top(x, y) == SINGLE:
                ue.going = UP
            elif g != UP and src.bottom(x, y) == SINGLE:
                ue.going = DOWN
            elif g != LEFT and src.right(x, y) == SINGLE:
                ue.going = RIGHT
            elif g != RIGHT and src.left(x, y) == SINGLE:
                ue.going = LEFT
            else:
                raise ParseError("The parser encountered an internal error.", x, y, filename)
            ue.ex, ue.ey = x, y

    for y in range(len(L)):
        for x in range(len(L[y])):
            if L[y][x] != " " and (x, y) not in visited and not any(b.contains(x, y) for b in nodes):
                raise ParseError("Stray line not connected to any program or function.", x, y, filename)

    # --- group into declarations / program
    remaining_nodes = list(nodes)
    remaining_edges = list(edges)

    def collect(initial):
        these = {id(initial): initial}
        remaining_nodes.remove(initial)
        mine = []
        changed = True
        while changed:
            changed = False
            for e in list(remaining_edges):
                if id(e.start) in these or id(e.end) in these:
                    remaining_edges.remove(e)
                    mine.append(e)
                    for n in (e.start, e.end):
                        if id(n) not in these:
                            these[id(n)] = n
                            remaining_nodes.remove(n)
                    changed = True
        return list(these.values()), mine

    decls = []
    while True:
        d = next((n for n in remaining_nodes if n.type == DECL), None)
        if d is None:
            break
        ns, es = collect(d)
        decl = Declaration(ns, es, src)
        decl.init_function()
        decls.append(decl)

    program = None
    outs = [n for n in remaining_nodes if n.type == END]
    if len(outs) > 1:
        raise ParseError("Cannot have more than one program output.", outs[1].x, outs[1].y, filename)
    if outs:
        ns, es = collect(outs[0])
        program = Declaration(ns, es, src)
    stray = next((n for n in remaining_nodes if n.type != COMMENT), None)
    if stray:
        raise ParseError("Stray node unconnected to any declaration or program.", stray.x, stray.y, filename)
    if remaining_edges:
        e = remaining_edges[0]
        raise ParseError("Stray edge unconnected to any declaration or program.", e.sx, e.sy, filename)

    private = {}
    for decl in decls:
        if decl.name in ctx.public or decl.name in private:
            raise ParseError(f"Duplicate function declaration: ‘{decl.name}’.", decl.decl_node.x, decl.decl_node.y, filename)
        (private if decl.private else ctx.public)[decl.name] = decl
    for decl in decls + ([program] if program else []):
        for n in decl.nodes:
            if n.type == CALL and n.content(src) in private:
                ctx.private_by_call[n] = private[n.content(src)]
    return program


# ---------------------------------------------------------------- evaluation

def compute_deps(functions):
    """Lambda-parameter dependencies of every expression node (fixpoint)."""
    allnodes = []
    seen = set()

    def children(n):
        if isinstance(n, (Nand, Lt, Shl)):
            return [n.l, n.r]
        if isinstance(n, CallOut):
            return [c for c in n.call.inputs if c is not None]
        if isinstance(n, LamExpr):
            return [n.r1, n.r2]
        if isinstance(n, LamOut):
            return [n.inv.arg, n.inv.getter]
        return []

    stack = [o for f in functions for o in f.outputs if o is not None]
    while stack:
        n = stack.pop()
        if id(n) in seen:
            continue
        seen.add(id(n))
        allnodes.append(n)
        stack.extend(children(n))
    for n in allnodes:
        n.deps = frozenset([n]) if isinstance(n, LamParam) else frozenset()
    changed = True
    while changed:
        changed = False
        for n in allnodes:
            d = set(n.deps)
            for c in children(n):
                d |= c.deps
            if isinstance(n, LamExpr) and n.param is not None:
                d.discard(n.param)
            if len(d) != len(n.deps):
                n.deps = frozenset(d)
                changed = True


class Env:
    """A function-call frame (param is None) or a lambda-invocation scope."""
    __slots__ = ("parent", "param", "arg", "inputs", "memo")

    def __init__(self, parent, param, arg, inputs):
        self.parent, self.param, self.arg, self.inputs = parent, param, arg, inputs
        self.memo = {}


class Interpreter:
    def __init__(self, stdin_value):
        self.stdin = stdin_value
        self.closures = [None]

    def eval(self, node, env):
        deps = node.deps
        e = env
        while e.param is not None and e.param not in deps:
            e = e.parent
        memo = e.memo
        try:
            return memo[node]
        except KeyError:
            pass
        t = type(node)
        if t is Nand:
            a = self.eval(node.l, e)
            v = -1 if a == 0 else ~(a & self.eval(node.r, e))
        elif t is CallOut:
            call = node.call
            frame = memo.get(call)
            if frame is None:
                frame = memo[call] = Env(None, None, None, [(i, e) if i is not None else None for i in call.inputs])
            v = self.eval(call.func.outputs[node.pos], frame)
        elif t is Inp:
            while e.parent is not None:
                e = e.parent
            n2, e2 = e.inputs[node.pos]
            v = self.eval(n2, e2)
        elif t is Lit:
            v = node.v
        elif t is Lt:
            a = self.eval(node.l, e)
            v = -1 if a < self.eval(node.r, e) else 0
        elif t is Shl:
            a = self.eval(node.l, e)
            b = self.eval(node.r, e)
            v = a << b if b >= 0 else a >> -b
        elif t is LamParam:
            n2, e2 = e.arg
            v = self.eval(n2, e2)
        elif t is LamExpr:
            v = len(self.closures)
            self.closures.append((node, e))
        elif t is LamOut:
            inv = node.inv
            scope = memo.get(inv)
            if scope is None:
                cid = self.eval(inv.getter, e)
                if not 1 <= cid < len(self.closures):
                    raise FuncitonError(f"Attempt to invoke lambda #{cid} which does not exist.")
                lam, cenv = self.closures[cid]
                if lam.param is None:
                    scope = cenv
                else:
                    scope = Env(cenv, lam.param, (inv.arg, e), None)
                memo[inv] = scope = (lam, scope)
            lam, scope = scope
            if node.pos == 1:
                v = self.eval(lam.r2, scope)
            elif node.pos == 2:
                v = self.eval(lam.r1, scope)
            else:
                raise FuncitonError("Attempt to retrieve lambda return value that does not exist.")
        elif t is StdIn:
            if self.stdin is None:
                self.stdin = string_to_int(sys.stdin.buffer.read().decode("utf-8"))
            v = self.stdin
        else:
            raise FuncitonError(f"unknown node {node!r}")
        memo[node] = v
        return v


def string_to_int(s):
    r = 0
    for i, c in enumerate(s):
        r |= (ord(c) or 0x110000) << (21 * i)
    return r


def int_to_string(n):
    out = []
    while n != 0 and n != -1:
        c = n & 0x1FFFFF
        out.append("\0" if c == 0x110000 else chr(c))
        n >>= 21
    return "".join(out)


def load(paths):
    ctx = Context()
    program = None
    for p in paths:
        files = sorted(os.path.join(p, f) for f in os.listdir(p) if f.endswith(".fnc")) if os.path.isdir(p) else [p]
        for f in files:
            with open(f, encoding="utf-8-sig") as fh:
                prog = parse_file(fh.read(), f, ctx)
            if prog is not None:
                if program is not None:
                    raise ParseError("Cannot have more than one program.", f=f)
                program = prog
    if program is None:
        raise ParseError("Source files do not contain a program (program must have an output).")
    main = program.parse(ctx)
    compute_deps(ctx.parsed.values())
    return main


def run(paths, stdin_value=None):
    main = load(paths)
    out = next(o for o in main.outputs if o is not None)
    return int_to_string(Interpreter(stdin_value).eval(out, Env(None, None, None, [None] * 4)))


def main(argv):
    stdin_value = None
    paths = []
    for a in argv:
        if a.startswith("-s"):
            stdin_value = string_to_int(a[2:])
        elif a.startswith("-i"):
            stdin_value = int(a[2:])
        else:
            paths.append(a)
    if not paths:
        print(__doc__, file=sys.stderr)
        return 1
    result = {}

    def work():
        try:
            result["out"] = run(paths, stdin_value)
        except FuncitonError as e:
            result["err"] = str(e)
        except (RecursionError, MemoryError) as e:  # never print a million-frame traceback
            result["err"] = f"Error: {type(e).__name__}: {str(e)[:300]}"

    sys.setrecursionlimit(10 ** 7)
    threading.stack_size(1 << 29)
    t = threading.Thread(target=work)
    t.start()
    t.join()
    if "err" in result:
        print(result["err"], file=sys.stderr)
        return 1
    if "out" not in result:
        return 1
    sys.stdout.buffer.write(result["out"].encode("utf-8", "surrogatepass"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
