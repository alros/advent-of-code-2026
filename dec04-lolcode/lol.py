#!/usr/bin/env python3
"""A small LOLCODE interpreter: the LOLCODE 1.2 core plus the 1.3 STRING
library (LEN, AT), enough for the solutions in this folder.

Usage: python3 lol.py program.lol < input
"""
import re
import sys
import unicodedata

sys.setrecursionlimit(10000)


class LolError(Exception):
    pass


# ---------------------------------------------------------------- lexer

TOKEN = re.compile(r'''\s*(?:
    (?P<str>"(?:[^":]|:.)*")
  | (?P<num>-?\d+\.\d*|-?\d*\.\d+|-?\d+)
  | (?P<z>'Z)
  | (?P<word>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<ell>\.\.\.|…)
  | (?P<sym>[?!,])
)''', re.X)

PHRASES = sorted([p.split() for p in [
    "I HAS A", "SUM OF", "DIFF OF", "PRODUKT OF", "QUOSHUNT OF", "MOD OF",
    "BIGGR OF", "SMALLR OF", "BOTH OF", "EITHER OF", "WON OF", "ALL OF",
    "ANY OF", "BOTH SAEM", "IS NOW A", "O RLY ?", "YA RLY", "NO WAI",
    "WTF ?", "IM IN YR", "IM OUTTA YR", "HOW IZ I", "IF U SAY SO",
    "FOUND YR", "I IZ", "CAN HAS", "AN YR"]], key=len, reverse=True)

BINOPS = {"SUM OF", "DIFF OF", "PRODUKT OF", "QUOSHUNT OF", "MOD OF",
          "BIGGR OF", "SMALLR OF", "BOTH OF", "EITHER OF", "WON OF",
          "BOTH SAEM", "DIFFRINT"}
TYPES = {"NUMBR", "NUMBAR", "YARN", "TROOF", "NOOB"}


def lex_line(text, lineno):
    toks, pos = [], 0
    while pos < len(text):
        if not text[pos:].strip():
            break
        m = TOKEN.match(text, pos)
        if not m:
            raise LolError(f"line {lineno}: cannot read {text[pos:].strip()!r}")
        pos = m.end()
        kind = m.lastgroup
        val = m.group(kind)
        if kind == "word" and val == "BTW":
            break
        toks.append((kind, val))
    return toks


def merge_phrases(toks):
    out, i = [], 0
    while i < len(toks):
        for ph in PHRASES:
            seg = toks[i:i + len(ph)]
            if len(seg) == len(ph) and all(t[1] == w and t[0] in ("word", "sym")
                                           for t, w in zip(seg, ph)):
                out.append(("word", " ".join(ph)))
                i += len(ph)
                break
        else:
            out.append(toks[i])
            i += 1
    return out


def lex(source):
    """Returns a list of statements, each (lineno, [tokens])."""
    stmts, pending, start = [], [], None
    lines = source.split("\n")
    i = 0
    while i < len(lines):
        lineno, text = i + 1, lines[i]
        i += 1
        if text.strip().startswith("OBTW"):
            while "TLDR" not in text:
                if i >= len(lines):
                    raise LolError("unterminated OBTW")
                text = lines[i]
                i += 1
            continue
        toks = lex_line(text, lineno)
        if start is None:
            start = lineno
        if toks and toks[-1][0] == "ell":
            pending += toks[:-1]
            continue
        toks = pending + toks
        pending = []
        cur = []
        for t in toks + [("sym", ",")]:
            if t == ("sym", ","):
                if cur:
                    stmts.append((start, merge_phrases(cur)))
                cur = []
            else:
                cur.append(t)
        start = None
    return stmts


# ---------------------------------------------------------------- parser

class Parser:
    def __init__(self, stmts):
        self.stmts = stmts
        self.i = 0

    # -- expressions over one statement's token list
    def expr(self, s):
        toks, line = s["toks"], s["line"]
        if s["p"] >= len(toks):
            raise LolError(f"line {line}: expression expected")
        kind, val = toks[s["p"]]
        s["p"] += 1
        if kind == "str":
            return ("yarn", val[1:-1])
        if kind == "num":
            return ("lit", float(val) if "." in val else int(val))
        if kind != "word":
            raise LolError(f"line {line}: unexpected {val!r}")
        if val == "WIN":
            return ("lit", True)
        if val == "FAIL":
            return ("lit", False)
        if val == "NOOB":
            return ("lit", None)
        if val in BINOPS:
            a = self.expr(s)
            self.skip(s, "AN")
            b = self.expr(s)
            return ("bin", val, a, b)
        if val == "NOT":
            return ("not", self.expr(s))
        if val in ("ALL OF", "ANY OF", "SMOOSH"):
            args = []
            while s["p"] < len(toks) and toks[s["p"]][1] != "MKAY":
                args.append(self.expr(s))
                self.skip(s, "AN")
            self.skip(s, "MKAY")
            return ("nary", val, args)
        if val == "MAEK":
            e = self.expr(s)
            self.skip(s, "A")
            return ("cast", e, self.word(s))
        if val == "I IZ":
            name = self.word(s)
            if self.peek(s) == "'Z":
                s["p"] += 1
                name = name + "'Z " + self.word(s)
            args = []
            if self.peek(s) == "YR":
                s["p"] += 1
                args.append(self.expr(s))
                while self.peek(s) == "AN YR":
                    s["p"] += 1
                    args.append(self.expr(s))
            self.skip(s, "MKAY")
            return ("call", name, args, line)
        return ("var", val, line)

    def peek(self, s):
        return s["toks"][s["p"]][1] if s["p"] < len(s["toks"]) else None

    def skip(self, s, word):
        if self.peek(s) == word:
            s["p"] += 1

    def word(self, s):
        if s["p"] >= len(s["toks"]) or s["toks"][s["p"]][0] != "word":
            raise LolError(f"line {s['line']}: identifier expected")
        s["p"] += 1
        return s["toks"][s["p"] - 1][1]

    def expect(self, s, word):
        if self.peek(s) != word:
            raise LolError(f"line {s['line']}: expected {word}, got {self.peek(s)}")
        s["p"] += 1

    def done(self, s):
        if s["p"] != len(s["toks"]):
            raise LolError(f"line {s['line']}: unexpected {self.peek(s)!r}")

    # -- statements
    def next_stmt(self):
        if self.i >= len(self.stmts):
            raise LolError("unexpected end of program")
        line, toks = self.stmts[self.i]
        self.i += 1
        return {"line": line, "toks": toks, "p": 0}

    def head(self):
        return self.stmts[self.i][1][0][1] if self.i < len(self.stmts) else None

    def block(self, enders):
        body = []
        while self.head() not in enders:
            if self.i >= len(self.stmts):
                raise LolError(f"missing {' / '.join(sorted(enders))}")
            body.append(self.statement())
        return body

    def program(self):
        s = self.next_stmt()
        self.expect(s, "HAI")
        body = self.block({"KTHXBYE"})
        return body

    def statement(self):
        s = self.next_stmt()
        toks, line = s["toks"], s["line"]
        h = toks[0][1]
        if h == "CAN HAS":
            return ("nop",)
        if h == "I HAS A":
            s["p"] = 1
            name = self.word(s)
            init = None
            if self.peek(s) == "ITZ":
                s["p"] += 1
                if self.peek(s) == "A":
                    s["p"] += 1
                    init = ("cast", ("lit", None), self.word(s))
                else:
                    init = self.expr(s)
            self.done(s)
            return ("decl", name, init, line)
        if h == "VISIBLE":
            s["p"] = 1
            args, nl = [], True
            while s["p"] < len(toks):
                if self.peek(s) == "!":
                    s["p"] += 1
                    nl = False
                    break
                args.append(self.expr(s))
                self.skip(s, "AN")
            self.done(s)
            return ("visible", args, nl)
        if h == "GIMMEH":
            s["p"] = 1
            name = self.word(s)
            self.done(s)
            return ("gimmeh", name, line)
        if h == "O RLY ?":
            self.done_after(s, 1)
            branches, default = [], None
            nxt = self.next_stmt()
            if nxt["toks"][0][1] != "YA RLY":
                raise LolError(f"line {nxt['line']}: YA RLY expected")
            branches.append((None, self.block({"MEBBE", "NO WAI", "OIC"})))
            while True:
                nxt = self.next_stmt()
                w = nxt["toks"][0][1]
                if w == "MEBBE":
                    nxt["p"] = 1
                    cond = self.expr(nxt)
                    self.done(nxt)
                    branches.append((cond, self.block({"MEBBE", "NO WAI", "OIC"})))
                elif w == "NO WAI":
                    default = self.block({"OIC"})
                elif w == "OIC":
                    return ("if", branches, default)
        if h == "WTF ?":
            self.done_after(s, 1)
            cases, default = [], None
            while True:
                nxt = self.next_stmt()
                w = nxt["toks"][0][1]
                if w == "OMG":
                    nxt["p"] = 1
                    lit = self.expr(nxt)
                    if lit[0] not in ("lit", "yarn"):
                        raise LolError(f"line {nxt['line']}: OMG needs a literal")
                    self.done(nxt)
                    cases.append((lit, self.block({"OMG", "OMGWTF", "OIC"})))
                elif w == "OMGWTF":
                    default = self.block({"OIC"})
                elif w == "OIC":
                    return ("switch", cases, default)
                else:
                    raise LolError(f"line {nxt['line']}: OMG expected")
        if h == "IM IN YR":
            s["p"] = 1
            label = self.word(s)
            op = var = cond = None
            if self.peek(s) in ("UPPIN", "NERFIN"):
                op = self.word(s)
                self.expect(s, "YR")
                var = self.word(s)
            if self.peek(s) in ("TIL", "WILE"):
                kind = self.word(s)
                cond = (kind, self.expr(s))
            self.done(s)
            body = self.block({"IM OUTTA YR"})
            end = self.next_stmt()
            end["p"] = 1
            if self.word(end) != label:
                raise LolError(f"line {end['line']}: loop label mismatch")
            return ("loop", op, var, cond, body)
        if h == "GTFO":
            self.done_after(s, 1)
            return ("gtfo",)
        if h == "HOW IZ I":
            s["p"] = 1
            name = self.word(s)
            params = []
            if self.peek(s) == "YR":
                s["p"] += 1
                params.append(self.word(s))
                while self.peek(s) == "AN YR":
                    s["p"] += 1
                    params.append(self.word(s))
            self.done(s)
            body = self.block({"IF U SAY SO"})
            self.next_stmt()
            return ("func", name, params, body)
        if h == "FOUND YR":
            s["p"] = 1
            e = self.expr(s)
            self.done(s)
            return ("found", e)
        if len(toks) > 1 and toks[1][1] == "R" and toks[0][0] == "word":
            s["p"] = 2
            e = self.expr(s)
            self.done(s)
            return ("assign", h, e, line)
        if len(toks) > 1 and toks[1][1] == "IS NOW A":
            s["p"] = 2
            t = self.word(s)
            self.done(s)
            return ("assign", h, ("cast", ("var", h, line), t), line)
        e = self.expr(s)
        self.done(s)
        return ("expr", e)

    def done_after(self, s, n):
        s["p"] = n
        self.done(s)


# ---------------------------------------------------------------- runtime

class Break(Exception):
    pass


class Return(Exception):
    def __init__(self, value):
        self.value = value


class Env:
    def __init__(self, parent=None, frame=None):
        self.vars = {}
        self.parent = parent
        self.frame = frame or self   # where IT lives

    def find(self, name, line):
        e = self
        while e:
            if name in e.vars:
                return e
            e = e.parent
        raise LolError(f"line {line}: unknown variable {name}")


def type_of(v):
    if v is None:
        return "NOOB"
    if isinstance(v, bool):
        return "TROOF"
    if isinstance(v, int):
        return "NUMBR"
    if isinstance(v, float):
        return "NUMBAR"
    return "YARN"


def to_bool(v):
    return bool(v)


def to_num(v):
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, (int, float)):
        return v
    if isinstance(v, str):
        try:
            return float(v) if "." in v else int(v)
        except ValueError:
            raise LolError(f"cannot cast {v!r} to a number")
    raise LolError("cannot cast NOOB to a number")


def to_str(v):
    if isinstance(v, bool):
        return "WIN" if v else "FAIL"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return "%.2f" % v
    if v is None:
        raise LolError("cannot cast NOOB to a YARN")
    return v


def cast(v, t):
    if t == "TROOF":
        return to_bool(v)
    if t == "YARN":
        return "" if v is None else to_str(v)
    if t == "NUMBR":
        return 0 if v is None else int(to_num(v))
    if t == "NUMBAR":
        return 0.0 if v is None else float(to_num(v))
    if t == "NOOB":
        return None
    raise LolError(f"unknown type {t}")


def c_div(a, b):
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


class Interp:
    def __init__(self, out):
        self.funcs = {
            "STRING'Z LEN": lambda s: len(to_str(s)),
            "STRING'Z AT": self.string_at,
        }
        self.out = out

    @staticmethod
    def string_at(s, i):
        s, i = to_str(s), to_num(i)
        if not 0 <= i < len(s):
            raise LolError(f"STRING'Z AT: index {i} out of range")
        return s[i]

    def yarn(self, raw, env):
        out, i = [], 0
        while i < len(raw):
            c = raw[i]
            if c != ":":
                out.append(c)
                i += 1
                continue
            n = raw[i + 1]
            i += 2
            if n in "{([":
                close = {"{": "}", "(": ")", "[": "]"}[n]
                j = raw.index(close, i)
                body, i = raw[i:j], j + 1
                if n == "{":
                    out.append(to_str(env.find(body, "?").vars[body]))
                elif n == "(":
                    out.append(chr(int(body, 16)))
                else:
                    out.append(unicodedata.lookup(body))
            else:
                out.append({")": "\n", ">": "\t", "o": "\a", '"': '"', ":": ":"}[n])
        return "".join(out)

    def eval(self, e, env):
        k = e[0]
        if k == "lit":
            return e[1]
        if k == "yarn":
            return self.yarn(e[1], env)
        if k == "var":
            if e[1] == "IT":
                return env.frame.vars.get("IT")
            return env.find(e[1], e[2]).vars[e[1]]
        if k == "not":
            return not to_bool(self.eval(e[1], env))
        if k == "cast":
            return cast(self.eval(e[1], env), e[2])
        if k == "nary":
            vals = [self.eval(a, env) for a in e[2]]
            if e[1] == "SMOOSH":
                return "".join(to_str(v) for v in vals)
            f = all if e[1] == "ALL OF" else any
            return f(to_bool(v) for v in vals)
        if k == "bin":
            op = e[1]
            a, b = self.eval(e[2], env), self.eval(e[3], env)
            if op == "BOTH SAEM" or op == "DIFFRINT":
                num = lambda v: type_of(v) in ("NUMBR", "NUMBAR")
                same = (a == b) if num(a) and num(b) else \
                    (type_of(a) == type_of(b) and a == b)
                return same if op == "BOTH SAEM" else not same
            if op in ("BOTH OF", "EITHER OF", "WON OF"):
                a, b = to_bool(a), to_bool(b)
                return {"BOTH OF": a and b, "EITHER OF": a or b, "WON OF": a != b}[op]
            a, b = to_num(a), to_num(b)
            if isinstance(a, float) or isinstance(b, float):
                a, b = float(a), float(b)
            if op == "SUM OF":
                return a + b
            if op == "DIFF OF":
                return a - b
            if op == "PRODUKT OF":
                return a * b
            if op == "BIGGR OF":
                return max(a, b)
            if op == "SMALLR OF":
                return min(a, b)
            if b == 0:
                raise LolError("division by zero")
            if op == "QUOSHUNT OF":
                return a / b if isinstance(a, float) else c_div(a, b)
            if op == "MOD OF":
                return a - b * (int(a / b) if isinstance(a, float) else c_div(a, b))
        if k == "call":
            name, args, line = e[1], e[2], e[3]
            if name not in self.funcs:
                raise LolError(f"line {line}: unknown function {name}")
            f = self.funcs[name]
            vals = [self.eval(a, env) for a in args]
            if callable(f):
                return f(*vals)
            params, body = f
            if len(params) != len(vals):
                raise LolError(f"line {line}: {name} wants {len(params)} args")
            fenv = Env()
            fenv.vars.update(zip(params, vals))
            try:
                self.run(body, fenv)
            except Return as r:
                return r.value
            except Break:
                return None
            return fenv.vars.get("IT")
        raise LolError(f"bad expression {e}")

    def run(self, body, env):
        for st in body:
            self.exec(st, env)

    def exec(self, st, env):
        k = st[0]
        if k == "nop":
            return
        if k == "decl":
            if st[1] in env.vars:
                raise LolError(f"line {st[3]}: {st[1]} already declared")
            env.vars[st[1]] = None if st[2] is None else self.eval(st[2], env)
        elif k == "assign":
            v = self.eval(st[2], env)
            if st[1] == "IT":
                env.frame.vars["IT"] = v
            else:
                env.find(st[1], st[3]).vars[st[1]] = v
        elif k == "expr":
            env.frame.vars["IT"] = self.eval(st[1], env)
        elif k == "visible":
            self.out.write("".join(to_str(self.eval(a, env)) for a in st[1])
                           + ("\n" if st[2] else ""))
        elif k == "gimmeh":
            line = sys.stdin.readline()
            env.find(st[1], st[2]).vars[st[1]] = line.rstrip("\r\n")
        elif k == "if":
            it = env.frame.vars.get("IT")
            for i, (cond, body) in enumerate(st[1]):
                ok = to_bool(it) if i == 0 else to_bool(self.eval(cond, env))
                if ok:
                    return self.run(body, env)
            if st[2] is not None:
                self.run(st[2], env)
        elif k == "switch":
            it = env.frame.vars.get("IT")
            start = None
            for i, (lit, _) in enumerate(st[1]):
                if type_of(self.eval(lit, env)) == type_of(it) and self.eval(lit, env) == it:
                    start = i
                    break
            try:
                if start is not None:
                    for _, body in st[1][start:]:
                        self.run(body, env)
                if st[2] is not None:
                    self.run(st[2], env)
            except Break:
                pass
        elif k == "loop":
            _, op, var, cond, body = st
            lenv = Env(env, env.frame)
            if var is not None:
                lenv.vars[var] = 0
            try:
                while True:
                    if cond is not None:
                        c = to_bool(self.eval(cond[1], lenv))
                        if (cond[0] == "TIL") == c:
                            break
                    self.run(body, Env(lenv, env.frame))
                    if var is not None:
                        cur = lenv.vars[var]
                        lenv.vars[var] = to_num(cur) + (1 if op == "UPPIN" else -1)
            except Break:
                pass
        elif k == "gtfo":
            raise Break()
        elif k == "func":
            self.funcs[st[1]] = (st[2], st[3])
        elif k == "found":
            raise Return(self.eval(st[1], env))
        else:
            raise LolError(f"bad statement {st}")


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: lol.py program.lol < input")
    with open(sys.argv[1]) as f:
        src = f.read()
    try:
        prog = Parser(lex(src)).program()
        interp = Interp(sys.stdout)
        # functions are visible before their definition, like in lci
        for st in prog:
            if st[0] == "func":
                interp.exec(st, None)
        interp.run(prog, Env())
    except LolError as e:
        sys.stdout.flush()
        sys.exit(f"lol.py: {e}")


if __name__ == "__main__":
    main()
