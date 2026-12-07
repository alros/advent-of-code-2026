#!/usr/bin/env python3
"""pietc: compile a tiny structured language (.pal) into a Piet program (.png).

usage: python3 pietc.py [--profile sample-input] [--codel N] [--max-height H] [--decorate]
                       source.pal out.png
                                               compile; --codel N draws every codel as an
                                               NxN square (run with piet.py --codel N),
                                               --max-height H splits taller block columns
                                               (--hot-height H2: limit for the blocks that
                                               make 90% of the profile's dispatches, 3H),
                                               --decorate paints the unused black codels
       python3 pietc.py --sim source.pal       run the compiled stack code directly
                                               (no image; for debugging the compiler)
       python3 pietc.py --stats source.pal     print block/op statistics

Language
--------
    x = expr                 assignment (variables are implicit, start at 0)
    mem[expr] = expr         heap store
    alloc expr               append a value to the heap (hsize += 1)
    x = readc()              read one char, -1 at end of input
    printn expr / printc expr / prints "text"  (\n allowed)
    if expr { } elif expr { } else { }
    while expr { }   break   continue
    def name { ... return }  call name     (non-recursive subroutines)
    halt
  expr: integers, 'c' chars, "str" (the base-131 hash of a string), variables,
        hsize, mem[expr], unary - !, * / %, + -, < <= > >= == !=, &&, || (no short-circuit)

Runtime model (how it maps onto Piet's single stack)
----------------------------------------------------
    bottom [ heap[0] ... heap[hsize-1] ] [ r(m-1) ... r1 r0 ] [ temps ] top
  Variables live in a fixed frame of m slots on top of the heap, so a variable
  is always at a depth known at compile time (temps are tracked statically) and is
  read/written with `roll`.  The heap grows below the frame (alloc = roll the
  value under the frame); heap[i] is at depth temps + m + hsize - i, computed at
  run time and fed to `roll`.

Image layout
------------
  The code is split into basic blocks.  Every block ends by leaving the id of the
  next block on the stack.  A dispatcher row runs left to right; for each block k
  it does `push 1, sub, dup, not, pointer`: when the id reaches 0 the pointer turns
  the DP down into block k's code, laid out as a vertical column hanging below the
  dispatcher.  Each column ends in a white strip that slides into a white bus at
  the bottom of the image, which leads left, up the white left edge and back into
  the dispatcher.  Id 0 never matches and runs into a trap at the end of the row
  (= halt).  Blocks inside loops get the lowest ids, since dispatching to id k
  costs 5k steps.
"""
import sys
import re
from functools import lru_cache

# ---------------------------------------------------------------- lexer/parser

TOKEN = re.compile(r"""\s*(?:(\#[^\n]*)|(\d+)|('(?:\\.|[^'])')|("[^"]*")|([A-Za-z_]\w*)|
                       (==|!=|<=|>=|&&|\|\||[-+*/%<>=!(){}\[\];,]))""", re.X)
ESC = {"n": 10, "r": 13, "t": 9, "\\": 92, "'": 39, "0": 0}


def strhash(s):
    h = 0
    for ch in s.encode():
        h = h * 131 + ch
    return h


def lex(src):
    toks, pos = [], 0
    src = src.rstrip()
    while pos < len(src):
        m = TOKEN.match(src, pos)
        if not m or m.end() == pos:
            raise SyntaxError("bad char at %r" % src[pos:pos + 20])
        pos = m.end()
        com, num, ch, st, ident, op = m.groups()
        if com:
            continue
        if num:
            toks.append(("num", int(num)))
        elif ch:
            body = ch[1:-1]
            toks.append(("num", ESC[body[1]] if body[0] == "\\" else ord(body)))
        elif st:
            toks.append(("str", st[1:-1]))
        elif ident:
            toks.append(("id", ident))
        else:
            toks.append(("op", op))
    toks.append(("eof", None))
    return toks


class Parser:
    KW = {"if", "elif", "else", "while", "break", "continue", "def", "call", "return",
          "printn", "printc", "prints", "alloc", "halt", "mem", "readc"}

    def __init__(self, toks):
        self.t, self.i = toks, 0

    def peek(self, k=0):
        return self.t[self.i + k]

    def next(self):
        tok = self.t[self.i]
        self.i += 1
        return tok

    def accept(self, val):
        if self.peek()[1] == val and self.peek()[0] in ("op", "id"):
            self.i += 1
            return True
        return False

    def expect(self, val):
        if not self.accept(val):
            raise SyntaxError("expected %r, got %r" % (val, self.peek()))

    def program(self):
        body = []
        while self.peek()[0] != "eof":
            body.append(self.stmt())
        return body

    def block(self):
        self.expect("{")
        body = []
        while not self.accept("}"):
            body.append(self.stmt())
        return body

    def stmt(self):
        while self.accept(";"):
            pass
        kind, val = self.next()
        if kind != "id":
            raise SyntaxError("statement expected, got %r" % ((kind, val),))
        if val == "if":
            arms = [(self.expr(), self.block())]
            other = None
            while True:
                if self.accept("elif"):
                    arms.append((self.expr(), self.block()))
                elif self.accept("else"):
                    other = self.block()
                    break
                else:
                    break
            return ("if", arms, other)
        if val == "while":
            return ("while", self.expr(), self.block())
        if val in ("break", "continue", "return", "halt"):
            return (val,)
        if val == "def":
            return ("def", self.next()[1], self.block())
        if val == "call":
            return ("call", self.next()[1])
        if val == "prints":
            kind, text = self.next()
            if kind != "str":
                raise SyntaxError("prints needs a string literal")
            return ("prints", text.replace("\\n", "\n"))
        if val in ("printn", "printc", "alloc"):
            return (val, self.expr())
        if val == "mem":
            self.expect("[")
            idx = self.expr()
            self.expect("]")
            self.expect("=")
            return ("store", idx, self.expr())
        if val in self.KW or val == "hsize":
            raise SyntaxError("unexpected %r" % val)
        self.expect("=")
        if self.peek() == ("id", "readc"):
            self.next()
            self.expect("(")
            self.expect(")")
            return ("readc", val)
        return ("set", val, self.expr())

    LEVELS = [["||"], ["&&"], ["==", "!=", "<", "<=", ">", ">="], ["+", "-"], ["*", "/", "%"]]

    def expr(self, lvl=0):
        if lvl == len(self.LEVELS):
            return self.unary()
        left = self.expr(lvl + 1)
        while self.peek()[0] == "op" and self.peek()[1] in self.LEVELS[lvl]:
            op = self.next()[1]
            left = ("bin", op, left, self.expr(lvl + 1))
        return left

    def unary(self):
        if self.accept("-"):
            return ("bin", "-", ("num", 0), self.unary())
        if self.accept("!"):
            return ("not", self.unary())
        kind, val = self.next()
        if kind == "str":
            return ("num", strhash(val))
        if kind == "num":
            return ("num", val)
        if val == "(":
            e = self.expr()
            self.expect(")")
            return e
        if val == "mem":
            self.expect("[")
            e = self.expr()
            self.expect("]")
            return ("mem", e)
        if kind == "id" and val not in self.KW:
            return ("var", val)
        raise SyntaxError("bad expression at %r" % ((kind, val),))


# ---------------------------------------------------------------- constants

LIMIT = 400


def _small_costs():
    cost = [0] * (LIMIT + 1)
    how = [None] * (LIMIT + 1)
    for n in range(1, LIMIT + 1):
        cost[n], how[n] = n, ("push",)
        for a in range(1, n // 2 + 1):
            c = cost[a] + cost[n - a] + 1
            if c < cost[n]:
                cost[n], how[n] = c, ("add", a, n - a)
        for a in range(2, int(n ** 0.5) + 1):
            if n % a == 0:
                c = cost[a] + cost[n // a] + 1
                if c < cost[n]:
                    cost[n], how[n] = c, ("mul", a, n // a)
                if a * a == n and cost[a] + 2 < cost[n]:
                    cost[n], how[n] = cost[a] + 2, ("sq", a)
    return cost, how


SMALL_COST, SMALL_HOW = _small_costs()
BASES = list(range(2, 17)) + [31, 32, 64, 100, 128, 131, 256]


@lru_cache(maxsize=None)
def const_plan(n):
    """-> (cost in codels, list of primitive ops)."""
    if n == 0:
        return 2, [("push", 1), "not"]
    if n < 0:
        c, ops = const_plan(-n)
        return c + 3, [("push", 1), "not"] + ops + ["sub"]
    if n <= LIMIT:
        how = SMALL_HOW[n]
        if how[0] == "push":
            return n, [("push", n)]
        if how[0] == "sq":
            c, ops = const_plan(how[1])
            return c + 2, ops + ["dup", "mul"]
        ca, oa = const_plan(how[1])
        cb, ob = const_plan(how[2])
        return ca + cb + 1, oa + ob + [how[0]]
    best = None
    for k in BASES:
        q, r = divmod(n, k)
        if q < 1:
            continue
        cq, oq = const_plan(q)
        ck, ok = const_plan(k)
        c, ops = cq + ck + 1, oq + ok + ["mul"]
        if r:
            cr, orr = const_plan(r)
            c, ops = c + cr + 1, ops + orr + ["add"]
        if best is None or c < best[0]:
            best = (c, ops)
    return best


def ops_cost(ops):
    return sum(o[1] if isinstance(o, tuple) else 1 for o in ops)


# ---------------------------------------------------------------- codegen

class Ref:
    """Symbolic block id, resolved after blocks are numbered."""

    def __init__(self, blk):
        self.blk = blk


class Block:
    def __init__(self, depth, entry_t=0):
        self.ops = []        # primitive ops: "add", ("push", n), ("const", n|Ref)
        self.term = None     # ("jump", B) | ("branch", T, F, isbool) | ("dyn",) | ("halt",)
        self.depth = depth
        self.entry_t = entry_t
        self.id = None


BOOL_OPS = {"==", "!=", "<", "<=", ">", ">=", "&&", "||"}


class Compiler:
    def __init__(self, ast):
        self.ast = ast
        self.blocks = []
        self.subs = {}
        uses = {"hsize": 0}
        self.count_vars(ast, uses)
        self.subdefs = {}
        self.find_defs(ast)
        for name in self.subdefs:
            uses["__ret_" + name] = 1
        order = sorted(uses, key=lambda v: -uses[v])
        self.reg = {v: j for j, v in enumerate(order)}
        self.m = len(order)

    def count_vars(self, node, uses):
        if isinstance(node, list):
            for x in node:
                self.count_vars(x, uses)
        elif isinstance(node, tuple) and node:
            if node[0] in ("var", "set", "readc"):
                uses[node[1]] = uses.get(node[1], 0) + 1
            if node[0] in ("mem", "store", "alloc"):
                uses["hsize"] += 1
            for x in node[1:]:
                if isinstance(x, (list, tuple)):
                    self.count_vars(x, uses)

    def find_defs(self, node):
        for st in node:
            if st[0] == "def":
                self.subdefs[st[1]] = st[2]

    # -- block helpers
    def new_block(self, depth, entry_t=0):
        b = Block(depth, entry_t)
        self.blocks.append(b)
        return b

    def emit(self, *ops):
        self.cur.ops.extend(ops)

    def const(self, n):
        self.cur.ops.append(("const", n))

    def end(self, term):
        if self.cur.term is None:
            self.cur.term = term

    # -- stack access
    def pick(self, d):
        """copy the element at depth d (1 = top) onto the top."""
        if d == 1:
            self.emit("dup")
        else:
            self.roll_up(d)
            self.emit("dup")
            self.const(d + 1)
            self.const(1)
            self.emit("roll")

    def roll_up(self, d):
        """bring the element at depth d to the top: roll(d, -1) == roll(d, d-1)."""
        self.const(d)
        if const_plan(d - 1)[0] <= const_plan(-1)[0]:
            self.const(d - 1)
        else:
            self.const(-1)
        self.emit("roll")

    def put(self, d):
        """pop the top value into the slot at depth d (counted without the value)."""
        if d == 1:
            self.const(2)
            self.const(1)
            self.emit("roll", "pop")
            return
        self.roll_up(d + 1)
        self.emit("pop")
        self.const(d)
        self.const(1)
        self.emit("roll")

    def load_var(self, name, t):
        self.pick(t + self.reg[name] + 1)

    def store_var(self, name, t):
        self.put(t + self.reg[name] + 1)

    # -- expressions: return True if the value is known to be 0/1
    def expr(self, e, t):
        k = e[0]
        if k == "num":
            self.const(e[1])
            return e[1] in (0, 1)
        if k == "var":
            self.load_var(e[1], t)
            return False
        if k == "not":
            self.expr(e[1], t)
            self.emit("not")
            return True
        if k == "mem":
            self.load_var("hsize", t)
            self.expr(e[1], t + 1)
            self.emit("sub")
            self.const(t + self.m)
            # dynamic pick: [D] -> heap value (D = depth without D itself)
            self.emit("add", "dup")
            self.const(1)
            self.emit("add")
            self.const(-1)
            self.emit("roll", "dup")
            self.const(3)
            self.const(-1)
            self.emit("roll")
            self.const(1)
            self.emit("add")
            self.const(1)
            self.emit("roll")
            return False
        _, op, a, b = e
        if op in ("&&", "||"):
            for x in (a, b):
                if not self.expr(x, t + (x is b)):
                    self.emit("not", "not")
            if op == "&&":
                self.emit("mul")
            else:
                self.emit("add", "not", "not")
            return True
        if op in ("<", ">="):
            self.expr(b, t)
            self.expr(a, t + 1)
        else:
            self.expr(a, t)
            self.expr(b, t + 1)
        prim = {"+": ["add"], "-": ["sub"], "*": ["mul"], "/": ["div"], "%": ["mod"],
                "==": ["sub", "not"], "!=": ["sub", "not", "not"],
                ">": ["greater"], "<": ["greater"],
                "<=": ["greater", "not"], ">=": ["greater", "not"]}[op]
        self.emit(*prim)
        return op in BOOL_OPS

    # -- statements
    def stmts(self, body, depth):
        for st in body:
            self.stmt(st, depth)

    def stmt(self, st, depth):
        k = st[0]
        if self.cur.term is not None:  # unreachable code after break/return/...
            self.cur = self.new_block(depth)
        if k == "set":
            self.expr(st[2], 0)
            self.store_var(st[1], 0)
        elif k == "store":
            self.expr(st[2], 0)
            self.load_var("hsize", 1)
            self.expr(st[1], 2)
            self.emit("sub")
            self.const(self.m)
            # dynamic store: [v, D] -> slot at depth D (counted without v and D)
            self.emit("add", "dup")
            self.const(2)
            self.emit("add")
            self.const(-1)
            self.emit("roll", "pop")
            self.const(1)
            self.emit("roll")
        elif k == "alloc":
            self.expr(st[1], 0)
            self.const(self.m + 1)
            self.const(1)
            self.emit("roll")
            self.load_var("hsize", 0)
            self.const(1)
            self.emit("add")
            self.store_var("hsize", 0)
        elif k == "readc":
            # sentinel 0, in(char); at EOF nothing is pushed
            self.const(0)
            self.emit("in_char", "dup", "not")
            got = self.new_block(depth, entry_t=2)
            eof = self.new_block(depth, entry_t=1)
            join = self.new_block(depth)
            self.end(("branch", eof, got, True))
            self.cur = got
            self.store_var(st[1], 1)
            self.emit("pop")
            self.end(("jump", join))
            self.cur = eof
            self.emit("pop")
            self.const(-1)
            self.store_var(st[1], 0)
            self.end(("jump", join))
            self.cur = join
        elif k == "prints":
            for ch in st[1]:
                self.const(ord(ch))
                self.emit("out_char")
        elif k in ("printn", "printc"):
            self.expr(st[1], 0)
            self.emit("out_num" if k == "printn" else "out_char")
        elif k == "if":
            join = self.new_block(depth)
            for cond, body in st[1]:
                isb = self.expr(cond, 0)
                then = self.new_block(depth)
                other = self.new_block(depth)
                self.end(("branch", then, other, isb))
                self.cur = then
                self.stmts(body, depth)
                self.end(("jump", join))
                self.cur = other
            if st[2]:
                self.stmts(st[2], depth)
            self.end(("jump", join))
            self.cur = join
        elif k == "while":
            head = self.new_block(depth + 1)
            exitb = self.new_block(depth)
            self.end(("jump", head))
            self.cur = head
            if st[1] == ("num", 1):
                body = head
            else:
                isb = self.expr(st[1], 0)
                body = self.new_block(depth + 1)
                self.end(("branch", body, exitb, isb))
            self.cur = body
            self.loops.append((head, exitb))
            self.stmts(st[2], depth + 1)
            self.loops.pop()
            self.end(("jump", head))
            self.cur = exitb
        elif k == "break":
            self.end(("jump", self.loops[-1][1]))
        elif k == "continue":
            self.end(("jump", self.loops[-1][0]))
        elif k == "halt":
            self.end(("halt",))
        elif k == "def":
            pass  # compiled separately
        elif k == "call":
            name = st[1]
            ret = self.new_block(depth)
            self.const(Ref(ret))
            self.store_var("__ret_" + name, 0)
            self.end(("jump", self.subs[name]))
            self.cur = ret
        elif k == "return":
            self.load_var("__ret_" + self.cur_sub, 0)
            self.end(("dyn",))
        else:
            raise SyntaxError("unknown statement %r" % (k,))

    def call_depths(self, body, depth, out):
        for st in body:
            if st[0] == "call":
                out[st[1]] = max(out.get(st[1], 0), depth)
            elif st[0] == "while":
                self.call_depths(st[2], depth + 1, out)
            elif st[0] == "if":
                for _, b in st[1]:
                    self.call_depths(b, depth, out)
                if st[2]:
                    self.call_depths(st[2], depth, out)
            elif st[0] == "def":
                self.call_depths(st[2], 0, out)

    def compile(self, max_height=None, keep=(), hot_height=None):
        self.hot_height = hot_height or 3 * (max_height or 0)
        self.loops = []
        depths = {}
        self.call_depths(self.ast, 0, depths)
        for _ in range(3):  # calls from inside subs
            for name, body in self.subdefs.items():
                self.call_depths(body, depths.get(name, 0), depths)
        for name in self.subdefs:
            self.subs[name] = self.new_block(depths.get(name, 0))
        entry = self.new_block(0)
        self.cur = entry
        self.stmts(self.ast, 0)
        self.end(("halt",))
        for name, body in self.subdefs.items():
            self.cur = self.subs[name]
            self.cur_sub = name
            self.stmts(body, depths.get(name, 0))
            self.end(("halt",))
        # the first block creates the variables (m zeros), then jumps to the program
        start = self.new_block(0)
        start.ops = [("const", 0)] + ["dup"] * (self.m - 1)
        start.term = ("jump", entry)
        if max_height:
            self.split(max_height, keep, self.hot_height)
        # keep reachable blocks only
        seen, todo = set(), [start]
        for blk in self.blocks:
            for o in blk.ops:
                if isinstance(o, tuple) and isinstance(o[1], Ref):
                    todo.append(o[1].blk)
        while todo:
            b = todo.pop()
            if id(b) in seen:
                continue
            seen.add(id(b))
            for x in b.term[1:]:
                if isinstance(x, Block):
                    todo.append(x)
        live = [b for b in self.blocks if id(b) in seen]
        live.sort(key=lambda b: -b.depth)  # stable: blocks in loops get small ids
        self.entry = start
        self.number(live)
        return self

    def split(self, max_height, keep=(), hot_height=None):
        """cut blocks whose column would be taller than max_height into a chain of
        blocks (each piece ends with a jump to the next).  Any cut point is valid: the
        dispatcher leaves the rest of the stack alone, so temporaries just stay there."""
        reserve = max(const_plan(i)[0] for i in range(1, 2 * len(self.blocks) + 50))

        def cost(o):
            if isinstance(o, tuple) and o[0] == "const":
                return reserve if isinstance(o[1], Ref) else const_plan(o[1])[0]
            if isinstance(o, tuple):  # ("push", n): a block of n codels
                return o[1]
            return 1

        def term_cost(t):
            return {"jump": reserve, "halt": 2, "dyn": 0}.get(t[0], 2 * reserve + 6)
        for i, b in enumerate(list(self.blocks)):
            # hot blocks: every cut costs a dispatch per execution, so cut them less
            limit = hot_height if i in keep else max_height
            budget = max(limit - reserve - 2, 8)
            # big constants (hashes of words) are expanded so that they can be cut too
            ops = []
            for o in b.ops:
                if isinstance(o, tuple) and o[0] == "const" and not isinstance(o[1], Ref) \
                        and const_plan(o[1])[0] > budget // 2:
                    ops.extend(const_plan(o[1])[1])
                else:
                    ops.append(o)
            b.ops = ops
            total = sum(cost(o) for o in b.ops) + term_cost(b.term)
            while total > limit - 2:
                used, cut = 0, 0
                while cut < len(b.ops) and used + cost(b.ops[cut]) <= budget:
                    used += cost(b.ops[cut])
                    cut += 1
                if cut == len(b.ops):  # the ops fit, the exit code does not: halve
                    cut = len(b.ops) // 2
                if cut == 0:
                    break
                rest = self.new_block(b.depth)
                rest.ops, rest.term = b.ops[cut:], b.term
                b.ops, b.term = b.ops[:cut], ("jump", rest)
                b = rest
                total = sum(cost(o) for o in b.ops) + term_cost(b.term)

    def number(self, live):
        """assign ids 1..n in the given order and emit the final primitive code."""
        for i, b in enumerate(live, 1):
            b.id = i
        self.live = live
        self.code = {}
        for b in live:
            ops = ["pop"]
            for o in b.ops + self.term_ops(b.term):
                if isinstance(o, tuple) and o[0] == "const":
                    v = o[1].blk.id if isinstance(o[1], Ref) else o[1]
                    ops.extend(const_plan(v)[1])
                else:
                    ops.append(o)
            self.code[b.id] = ops
        # the init column only pushes the first block's id; it must start with
        # `push 1` (the top-left codel is a single codel).  `push 1, dup, sub` leaves
        # a 0 at the very bottom of the stack, below the heap, where it is harmless.
        self.init = [("push", 1), "dup", "sub"] + const_plan(self.entry.id)[1]

    def reorder_by_profile(self, inp):
        """profile-guided numbering: dispatching to id k costs 5k Piet steps, so
        the most frequently entered blocks get the smallest ids."""
        import io
        counts = simulate(self, inp, io.StringIO())
        rank = {id(b): i for i, b in enumerate(self.live)}
        # the start block runs once, but gets id 1: then the init column only pushes 1
        self.number(sorted(self.live, key=lambda b: (b is not self.entry, -counts.get(b.id, 0),
                                                     rank[id(b)])))

    def term_ops(self, term):
        k = term[0]
        if k == "jump":
            return [("const", term[1].id)]
        if k == "halt":
            return [("const", 0)]
        if k == "dyn":
            return []
        _, tb, fb, isb = term
        T, F = tb.id, fb.id
        # A: id = F + c*(T-F)   B: id = T + !c*(F-T)
        a = ([] if isb else ["not", "not"]) + ([] if T - F == 1 else [("const", T - F), "mul"]) \
            + [("const", F), "add"]
        b = ["not"] + ([] if F - T == 1 else [("const", F - T), "mul"]) + [("const", T), "add"]

        def cost(ops):
            return sum(const_plan(o[1])[0] if isinstance(o, tuple) else 1 for o in ops)
        return a if cost(a) <= cost(b) else b


# ---------------------------------------------------------------- simulator

def simulate(comp, inp, out):
    s = []
    ipos = 0
    code = comp.code
    run_ops(comp.init, s, None, out)
    counts = {}
    while True:
        bid = s.pop()
        if bid not in code:
            return counts
        counts[bid] = counts.get(bid, 0) + 1
        s.append(0)
        ipos = run_ops(code[bid], s, (inp, ipos), out)


def run_ops(ops, s, io, out):
    ipos = io[1] if io else 0
    for o in ops:
        if isinstance(o, tuple):
            s.append(o[1])
        elif o == "pop":
            s.pop()
        elif o == "dup":
            s.append(s[-1])
        elif o == "not":
            s[-1] = 0 if s[-1] else 1
        elif o == "roll":
            n, d = s.pop(), s.pop()
            assert 0 < d <= len(s), (d, len(s))
            n %= d
            if n:
                s[-d:] = s[-n:] + s[-d:-n]
        elif o == "in_char":
            if ipos < len(io[0]):
                s.append(io[0][ipos])
                ipos += 1
        elif o == "out_num":
            out.write(str(s.pop()))
        elif o == "out_char":
            out.write(chr(s.pop()))
        else:
            a = s.pop()
            if o == "add":
                s[-1] += a
            elif o == "sub":
                s[-1] -= a
            elif o == "mul":
                s[-1] *= a
            elif o == "div":
                s[-1] //= a
            elif o == "mod":
                s[-1] %= a
            elif o == "greater":
                s[-1] = 1 if s[-1] > a else 0
            else:
                raise ValueError(o)
    return ipos


# ---------------------------------------------------------------- layout

OPCODE = {"push": (0, 1), "pop": (0, 2), "add": (1, 0), "sub": (1, 1), "mul": (1, 2),
          "div": (2, 0), "mod": (2, 1), "not": (2, 2), "greater": (3, 0), "pointer": (3, 1),
          "switch": (3, 2), "dup": (4, 0), "roll": (4, 1), "in_num": (4, 2),
          "in_char": (5, 0), "out_num": (5, 1), "out_char": (5, 2)}
WHITE, BLACK = (255, 255, 255), (0, 0, 0)


def after(color, op):
    dh, dl = OPCODE[op[0] if isinstance(op, tuple) else op]
    return ((color[0] + dh) % 6, (color[1] + dl) % 3)


def heights(ops):
    """codel heights of the blocks *after* the first op: block i is the source of op i+1."""
    hs = []
    for nxt in ops[1:]:
        hs.append(nxt[1] if isinstance(nxt, tuple) else 1)
    hs.append(1)
    return hs


def layout(comp, decorate=False):
    from piet import HUES
    n = len(comp.live)
    init = comp.init
    assert init[0] == ("push", 1)
    assert len(init) >= 3
    # init: I0 at (0,0); then a column at x=1 from row 0 where block i is the source
    # of init[i]; the last op lands on c0 = (1, r0), the dispatcher's first codel
    cells = {}
    col = (0, 0)
    cells[(0, 0)] = col
    col = after(col, init[0])
    y = 0
    for op in init[1:]:
        h = op[1] if isinstance(op, tuple) else 1
        for yy in range(y, y + h):
            cells[(1, yy)] = col
        y += h
        col = after(col, op)
    r0 = y
    cells[(1, r0)] = col
    x = 1
    columns = []
    for k in range(1, n + 1):
        for op in (("push", 1), "sub", "dup", "not", "pointer"):
            col = after(col, op)
            x += 1
            cells[(x, r0)] = col
        columns.append((x, col, comp.code[k]))
    bx = x
    # the block columns
    bottom = r0
    for cx, ccol, ops in columns:
        yy = r0 + 1
        col = after(ccol, ops[0])
        for op, h in zip(ops[1:] + [None], heights(ops)):
            for y2 in range(yy, yy + h):
                cells[(cx, y2)] = col
            yy += h
            if op is not None:
                col = after(col, op)
        bottom = max(bottom, yy - 1)
    R = bottom + 1
    W, H = bx + 4, R + 1
    px = [[BLACK] * W for _ in range(H)]
    for (cx, cy), (h, l) in cells.items():
        px[cy][cx] = HUES[h][l]
    for cx, _, _ in columns:  # white strips below each column
        for y2 in range(R, -1, -1):
            if px[y2][cx] != BLACK:
                break
            px[y2][cx] = WHITE
    for x2 in range(0, bx + 1):
        px[R][x2] = WHITE
    for y2 in range(r0, R + 1):
        px[y2][0] = WHITE
    # halt trap at the end of the dispatcher row
    px[r0][bx + 1] = WHITE
    trap = HUES[0][1] if px[r0][bx] != HUES[0][1] else HUES[1][1]
    for (tx, ty) in ((bx + 2, r0 - 1), (bx + 2, r0), (bx + 2, r0 + 1), (bx + 3, r0)):
        px[ty][tx] = trap
    if decorate:
        # codels that must stay black: something bumps into them on purpose
        keep = {(2, y) for y in range(r0)} | {(0, y) for y in range(1, r0)} | {(1, r0 + 1)}
        decor(px, lambda x, y: (x, y) in keep or x > bx, HUES)
    return px


def decor(px, keep_black, HUES):
    """Paint the never-executed black codels between the block columns (lanes at
    x = 1 + 5k): the two codels on each side of a lane take another shade of the
    lane's colour in that row, so every codel of code shows as a 5-wide brick.
    A painted codel never has the colour of an executed neighbour, so no executed
    block changes shape; painted codels may merge with each other, those blocks are
    never entered."""
    H, W = len(px), len(px[0])
    executed = [[px[y][x] != BLACK for x in range(W)] for y in range(H)]
    rgb2hl = {HUES[h][l]: (h, l) for h in range(6) for l in range(3)}
    for y in range(H):
        for x in range(W):
            if executed[y][x] or keep_black(x, y):
                continue
            d = (x - 1) % 5
            lane = x - d if d <= 2 else x + 5 - d
            if not (0 <= lane < W):
                continue
            src = px[y][lane]
            if src == WHITE:  # below the column's code: continue its last colour, darker
                yy = y
                while yy >= 0 and px[yy][lane] == WHITE:
                    yy -= 1
                src = px[yy][lane] if yy >= 0 else BLACK
                if src in rgb2hl:
                    src = HUES[rgb2hl[src][0]][2]
            if src not in rgb2hl:
                continue
            h, l = rgb2hl[src]
            avoid = {px[ny][nx] for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
                     if 0 <= nx < W and 0 <= ny < H and executed[ny][nx]}
            shades = (2, 1, 0) if px[y][lane] == WHITE else ((0, 2, 1) if l != 0 else (2, 1))
            for l2 in shades:
                if (l2 != l or px[y][lane] == WHITE) and HUES[h][l2] not in avoid:
                    px[y][x] = HUES[h][l2]
                    break


# ---------------------------------------------------------------- main

def main():
    args = sys.argv[1:]
    mode, profile, codel, max_height, decorate = "compile", None, 1, None, False
    hot_height = None
    while args and args[0].startswith("--"):
        a = args.pop(0)
        if a in ("--sim", "--stats"):
            mode = a[2:]
        elif a == "--profile":
            profile = open(args.pop(0), "rb").read()
        elif a == "--codel":
            codel = int(args.pop(0))
        elif a == "--decorate":
            decorate = True
        elif a == "--hot-height":
            hot_height = int(args.pop(0))
        elif a == "--max-height":
            max_height = int(args.pop(0))
        else:
            raise SystemExit(__doc__)
    ast = Parser(lex(open(args[0]).read())).program()
    keep = set()
    if max_height and profile is not None:
        # do not split the blocks that make up 90% of the dispatches in the profile
        c0 = Compiler(ast).compile()
        import io
        counts = simulate(c0, profile, io.StringIO())
        index = {id(b): i for i, b in enumerate(c0.blocks)}
        total, acc = sum(counts.values()), 0
        for bid, cnt in sorted(counts.items(), key=lambda kv: -kv[1]):
            if acc >= 0.9 * total:
                break
            keep.add(index[id(c0.live[bid - 1])])
            acc += cnt
    comp = Compiler(ast).compile(max_height, keep, hot_height)
    if profile is not None:
        comp.reorder_by_profile(profile)
    if mode == "sim":
        simulate(comp, sys.stdin.buffer.read(), sys.stdout)
    elif mode == "stats":
        print("registers:", comp.m, "blocks:", len(comp.live),
              "ops:", sum(len(c) for c in comp.code.values()) + len(comp.init))
    else:
        from piet import write_png
        px = layout(comp, decorate)
        write_png(args[1], px, codel)
        sys.stderr.write("%s: %dx%d codels (codel size %d), %d blocks, %d registers\n"
                         % (args[1], len(px[0]), len(px), codel, len(comp.live), comp.m))


if __name__ == "__main__":
    main()
