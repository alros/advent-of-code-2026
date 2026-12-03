#!/usr/bin/env python3
"""hellasm: a small assembler from (a subset of) HeLL to Malbolge.

HeLL ("Hellish Low-level Language") was designed by Matthias Lutter for his
assembler LMAO (https://lutter.cc/malbolge/assembler.html, GPLv3).  This file
is an independent Python implementation of the same idea:

  * parse a HeLL source (subset: .CODE/.DATA sections, labels, xlat2 cycle
    descriptions, numbers, chars, label references with R_/U_ prefixes,
    simple constant expressions, @offset blocks),
  * allocate code cells at addresses where the requested xlat2 cycle exists,
  * generate a Malbolge "initialization" prefix that writes every program cell
    into memory at run time and then jumps to ENTRY.

The initialization generator (constant-generation data modules, the
1433-character bootstrap blob, the D-register navigation and the constant
synthesis) is a port of LMAO's gen_init.c / initialize.c, so this file is
distributed under the GNU GPL v3 as well.

Usage: hellasm.py input.hell -o output.mb
"""
import argparse
import re
import sys

C0, C1, C2 = 0, 29524, 59048
C20, C21 = C2 - 2, C2 - 1
MEM = 59049

XLAT1 = "+b(29e*j1VMEKLyC})8&m#~W>qxdRp0wkrUo[D7,XTcA\"lI.v%{gJh4G\\-=O@5`_3i<?Z';FNQuY]szf$!BS/|t:Pn6^Ha"
XLAT2 = "5z]&gqtyfr$(we4{WP)H-Zn,[%\\3dL+Q;>U!pJS72FhOA1CB6v^=I_0/8|jsb9m<.TVac`uY*MK'X~xDl}REokN:#?G\"i@"

CMD_CHAR = {"Jmp": "i", "MovD": "j", "Rot": "*", "Opr": "p", "Out": "<", "In": "/", "Hlt": "v", "Nop": "o"}
REAL_OPS = set("ji*p</v")

# Bootstrap blob from LMAO (raw Malbolge).  It jumps over cells 2..98 and turns
# the cells 33..96 into the four "constant generation data modules".
INIT_BLOB = (
    'bP&A@?>=<;:9876543210/.-,+*)(\'&%$T"!~}|;]yxwvutslUSRQ.yx+i)J9edFb4`_^]\\yxwRQ)(TSRQ]m!G0KJIyxFvDa%_@?"=<5:98'
    '765.-2+*/.-,+*)(\'&%$#"!~}|utyrqvutsrqjonmPkjihgfedc\\DDYAA\\>>Y;;V886L5322G//D,,G))>&&A##!7~5:{y7xvuu,10/.-'
    ',+*)(\'&%$#"yb}|{zyxwvutmVqSohmOOjihafeHcEa`YAA\\[ZYRW:U7SLKP3NMLK-I,GFED&%%@?>=6;|9y70/4u210/o-n+k)"!gg$#"'
    '!x}`{zyxZvYtsrqSoRmlkjLhKfedcEaD_^]\\>Z=XWVU7S6QPON0LKDI,GFEDCBA#?"=};438y6543s1r/o-&%*k(\'&%e#d!~}|^z]xwvuW'
    'sVqponPlOjihgIeHcba`B^A\\[ZY;W:UTSR4PI2MLKJ,,AFE(&B;:?"~<}{zz165v3s+*/pn,mk)jh&ge#db~a_{^\\xwvoXsrqpRnmfkjM'
    'Kg`_GG\\aDB^A?[><X;9U86R53ONM0KJC,+FEDC&A@?!!6||3876w4-tr*/.-&+*)(\'&%$e"!~}|utyxwvutWlkponmlOjchg`edGba`_XW'
    '\\?ZYRQVOT7RQPINML/JIHAFEDC&A@?>!<;{98yw5.-ss*/pn,+lj(!~ff{"ca}`^z][wZXtWUqTRnQOkNLhgfIdcFaZ_^A\\[Z<XW:U8SR'
    'QPOHML/JIHG*ED=%%:?>=~;:{876w43210/(-,+*)(\'h%$d"ca}|_z\\rqYYnsVTpoRPledLLafIGcbE`BXW??TY<:V97S64P31M0.J-+G*'
    '(DCB%@?"=<;|98765.3210p.-n+$)i\'h%${"!~}|{zyxwvuXVlkpSQmlOjLbafIGcbE`BXW??TY<:V97S64P31M0.J-+G*(D\'%A@?"=<}'
    ':98y6543,1r/.o,+*)j\'&%eez!~a|^tsx[YutWUqjinQOkjMhJ`_dGEaDB^A?[><X;9U86R53O20LKJ-HG*ED\'BA@?>7~;:{y7x5.3210q.-'
    'n+*)jh&%$#"c~}`{z]rwvutWrkpohmPkjihafI^cba`_^A\\[>YXW:UTS5QP3NM0KJ-HGF?D\'BA:?>=~;:z8765v32s0/.-nl$#(ig%fd"'
    'ca}|_]yrqvYWsVTpSQmPNjMKgJHdGEa`_B]\\?ZY<WVUTMR5PO20LK.IHA))>CB%#?87}}49zx6wu3tr0qo-nl*ki\'hf$ec!~}`{^yxwvots'
    'rUponQlkMihKIe^]EEZ_B@\\?=Y<:V97S64P31M0.J-+GFE(C&A@?8=<;:{876w43s10qo-&%kk"\'hf$ec!b`|_]y\\ZvYWsVTpSQmlkNiL'
    'gf_dcba`C^]\\?ZY;WV97SLK33HM0.J-+G*(D\'%A$">!};|z8yw543t1r/('
)
assert len(INIT_BLOB) == 1433


# ----------------------------------------------------------------- ternary ops
def crazy(a, d):
    t = (1, 0, 0, 1, 0, 2, 2, 2, 1)  # t[a + 3*d]
    r, p = 0, 1
    for _ in range(10):
        r += t[a % 3 + 3 * (d % 3)] * p
        a //= 3
        d //= 3
        p *= 3
    return r


def rotr(v):
    return v // 3 + (v % 3) * 19683


def trits(v):
    return [(v // 3 ** i) % 3 for i in range(10)]


def decode(v, pos):
    return XLAT1[(v - 33 + pos) % 94]


def xl2(v):
    return ord(XLAT2[v - 33])


# --------------------------------------------------------------- xlat2 cycles
def cycle_matches(v, pos, desc):
    """Does the cell value v at address pos behave like the cycle desc?"""
    if len(desc) == 1:  # non loop-resistant: only the first execution counts
        want = CMD_CHAR[desc[0]]
        return decode(v, pos) == want
    orbit = [v]
    x = xl2(v)
    while x != v:
        orbit.append(x)
        x = xl2(x)
    n = len(desc)
    for k in range(len(orbit) * n):
        got = decode(orbit[k % len(orbit)], pos)
        want = desc[k % n]
        if want == "Nop":
            if got in REAL_OPS:
                return False
        elif got != CMD_CHAR[want]:
            return False
    return True


_cycle_cache = {}


def find_cycle_value(pos, desc, preinit=False):
    """Value for a code cell at pos.  preinit: the cell is part of the program
    file, so its initial value must also be a valid Malbolge instruction."""
    key = (pos % 94, tuple(desc), preinit)
    if key not in _cycle_cache:
        _cycle_cache[key] = next((v for v in range(33, 127) if cycle_matches(v, pos, desc)
                                  and (not preinit or decode(v, pos) in "ji*p</vo")), None)
    return _cycle_cache[key]


def nop_char(pos):
    """A character that is a (valid) Nop at pos."""
    return next(v for v in range(33, 127) if decode(v, pos) == "o")


def parse_cycle(tok):
    if tok == "RNop":
        return ["Nop", "Nop"]
    parts = tok.split("/")
    out = []
    for p in parts:
        if p == "RNop":
            out += ["Nop", "Nop"]
        elif p in CMD_CHAR:
            out.append(p)
        else:
            raise SyntaxError("unknown command in cycle: %r" % tok)
    return out


# ---------------------------------------------------------------------- parser
class Block:
    def __init__(self, kind):
        self.kind = kind      # 'code' or 'data'
        self.offset = None    # fixed address of first cell, if any
        self.cells = []       # code: list of cycle lists; data: list of expr / None
        self.labels = {}      # label -> index in cells
        self.addr = None


TOKEN_RE = re.compile(r"""
    (?P<str>"(?:[^"\\]|\\.)*")
  | (?P<chr>'(?:[^'\\]|\\.)')
  | (?P<op>>>|<<|[-+*/!()])
  | (?P<word>[A-Za-z_@.?][A-Za-z0-9_/.?:-]*|0t[0-2]+|\d+)
""", re.X)

ESC = {"n": "\n", "r": "\r", "t": "\t", "\\": "\\", '"': '"', "'": "'", "0": "\0"}


def unescape(s):
    out, i = [], 0
    while i < len(s):
        if s[i] == "\\":
            out.append(ESC[s[i + 1]])
            i += 2
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


def strip_comments(text):
    text = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n") + " ", text, flags=re.S)
    lines = []
    for line in text.split("\n"):
        res, q = [], None
        i = 0
        while i < len(line):
            ch = line[i]
            if q:
                res.append(ch)
                if ch == "\\":
                    res.append(line[i + 1]); i += 1
                elif ch == q:
                    q = None
            elif ch in "\"'":
                q = ch; res.append(ch)
            elif ch in ";#%" or line.startswith("//", i):
                break
            else:
                res.append(ch)
            i += 1
        lines.append(("".join(res), line.strip() == ""))
    return lines


def parse(text):
    blocks = []
    section = None
    cur = None
    in_brace = False

    def close():
        nonlocal cur
        if cur is not None and (cur.cells or cur.labels):
            blocks.append(cur)
        cur = None

    for line, blank in strip_comments(text):
        if blank and not in_brace:
            close()
            continue
        toks = [m for m in TOKEN_RE.finditer(line)]
        # sanity: everything except whitespace must be tokenised
        rest = TOKEN_RE.sub("", line).replace("{", "").replace("}", "")
        if rest.strip():
            raise SyntaxError("cannot parse: %r" % line)
        if "{" in line:
            close(); in_brace = True
        if line.strip() in (".CODE", ".DATA"):
            close()
            section = "code" if line.strip() == ".CODE" else "data"
            continue
        i = 0
        items = [(m.lastgroup, m.group(m.lastgroup)) for m in toks]
        while i < len(items):
            kind, val = items[i]
            if val in (".CODE", ".DATA"):
                if cur is not None and (cur.cells or cur.labels):
                    blocks.append(cur)
                cur = None
                section = "code" if val == ".CODE" else "data"
                i += 1
                continue
            if cur is None:
                cur = Block(section)
            if kind == "word" and val.startswith("@"):
                cur.offset = val[1:] or None
                if cur.offset is None:
                    i += 1
                    cur.offset = items[i][1]
                i += 1
                continue
            if kind == "word" and val.endswith(":"):
                cur.labels[val[:-1]] = len(cur.cells)
                i += 1
                continue
            if section == "code":
                cur.cells.append(parse_cycle(val))
                i += 1
                continue
            # data: parse an expression (operands joined by binary operators)
            expr, i = parse_expr(items, i, cur)
            if isinstance(expr, list):  # string
                cur.cells.extend(expr)
            else:
                cur.cells.append(expr)
        if "}" in line:
            in_brace = False
            close()
    close()
    return blocks


BINOPS = {"+", "-", "*", "/", ">>", "<<", "!"}


def parse_expr(items, i, block):
    lhs, i = parse_atom(items, i, block)
    if isinstance(lhs, list):
        # string, optionally followed by ", value" (not supported: keep simple)
        return lhs, i
    while i < len(items) and items[i][0] == "op" and items[i][1] in BINOPS:
        op = items[i][1]
        rhs, i = parse_atom(items, i + 1, block)
        lhs = ("op", op, lhs, rhs)
    return lhs, i


def parse_atom(items, i, block):
    kind, val = items[i]
    if kind == "op" and val == "(":
        e, i = parse_expr(items, i + 1, block)
        assert items[i][1] == ")"
        return e, i + 1
    if kind == "str":
        return [("num", ord(c)) for c in unescape(val[1:-1])], i + 1
    if kind == "chr":
        return ("num", ord(unescape(val[1:-1]))), i + 1
    if val in ("?", "?-"):
        return None, i + 1
    if val.startswith("0t"):
        return ("num", int(val[2:], 3)), i + 1
    if val.isdigit():
        return ("num", int(val)), i + 1
    consts = {"C0": C0, "C1": C1, "C2": C2, "C20": C20, "C21": C21, "EOF": C2}
    if val in consts:
        return ("num", consts[val]), i + 1
    if val.startswith("U_"):
        # U_ref label: subtract the distance to a later label of the same block
        target = items[i + 1][1]
        return ("uref", val[2:], target, len(block.cells)), i + 2
    if val.startswith("R_"):
        return ("ref", val[2:], 1), i + 1
    return ("ref", val, 0), i + 1


# ------------------------------------------------------------------- allocator
class Program:
    def __init__(self, blocks):
        self.blocks = blocks
        self.labels = {}
        for b in blocks:
            for name, idx in b.labels.items():
                if name in self.labels:
                    raise SyntaxError("duplicate label " + name)
                self.labels[name] = (b, idx)
        if "ENTRY" not in self.labels:
            raise SyntaxError("no ENTRY label")

    def addr(self, label):
        b, idx = self.labels[label]
        return b.addr + idx

    def allocate(self, code_lo, last_pre):
        """Code blocks go into the program file itself (addresses code_lo ..
        last_pre-2, after the initialization code), data blocks above
        last_pre (they are written by the initialization code)."""
        used = {}
        self.last_pre = last_pre

        def free(a, n, lo, hi):
            return a >= lo and a + n - 1 <= hi and all((a + k) not in used for k in range(n))

        fixed = [b for b in self.blocks if b.offset is not None]
        floating = [b for b in self.blocks if b.offset is None]
        for b in fixed:
            a = eval_offset(b.offset)
            if a <= last_pre:
                raise RuntimeError("fixed block at %d is below the program file end %d" % (a, last_pre))
            self._place(b, a, used, check=True)
        def file_ok(b):
            # cycles starting with Nop never fit into the program file (the
            # loader only accepts the 8 instruction characters)
            # (the whole block must fit at one common offset)
            return any(all(find_cycle_value(p + k, c, True) is not None for k, c in enumerate(b.cells))
                       for p in range(94))

        late = [b for b in floating if b.kind == "code" and not file_ok(b)]
        for b in [b for b in floating if b.kind == "code" and file_ok(b)]:
            # one reserved cell before the block: a jump to the block encrypts it
            a = code_lo + 1
            while not (free(a - 1, len(b.cells) + 1, code_lo, last_pre - 2) and self._cycles_ok(b, a)):
                a += 1
                if a > last_pre - 2:
                    raise MemoryError("code area too small")
            self._place(b, a, used)
        for b in late:
            a = last_pre + 2
            while not (free(a - 1, len(b.cells) + 1, last_pre + 1, MEM - 1) and self._cycles_ok(b, a)):
                a += 1
                if a >= MEM:
                    raise RuntimeError("out of memory")
            self._place(b, a, used)
        for b in [b for b in floating if b.kind == "data"]:
            a = last_pre + 1
            while not free(a, len(b.cells), last_pre + 1, MEM - 1):
                a += 1
                if a >= MEM:
                    raise RuntimeError("out of memory")
            self._place(b, a, used)
        self.used = used

    def _cycles_ok(self, b, a):
        pre = a <= self.last_pre
        return all(find_cycle_value(a + k, c, pre) is not None for k, c in enumerate(b.cells))

    def _place(self, b, a, used, check=False):
        b.addr = a
        if b.kind == "code":
            if check and not self._cycles_ok(b, a):
                raise RuntimeError("no xlat2 cycle for fixed code block at %d" % a)
            for k in range(-1, len(b.cells)):
                if a + k in used:
                    raise RuntimeError("overlap at %d" % (a + k))
                used[a + k] = (b, k)
        else:
            for k in range(len(b.cells)):
                if a + k in used:
                    raise RuntimeError("overlap at %d" % (a + k))
                used[a + k] = (b, k)

    def eval_cell(self, e, cell_index, block):
        kind = e[0]
        if kind == "num":
            return e[1]
        if kind == "ref":
            v = self.addr(e[1]) + e[2]
            return C2 if v == 0 else v - 1
        if kind == "uref":
            tb, tidx = self.labels[e[2]]
            assert tb is block and tidx > e[3]
            dist = tidx - e[3] - 1
            v = self.addr(e[1]) - dist
            return C2 if v == 0 else v - 1
        if kind == "op":
            l = self.eval_cell(e[2], cell_index, block)
            r = self.eval_cell(e[3], cell_index, block)
            op = e[1]
            if op == "+": v = l + r
            elif op == "-": v = l - r
            elif op == "*": v = l * r
            elif op == "/": v = l // r
            elif op == "!": v = crazy(l, r)
            elif op == ">>":
                v = l
                for _ in range(r % 10): v = rotr(v)
            elif op == "<<":
                v = l
                for _ in range((10 - r % 10) % 10): v = rotr(v)
            return v % MEM
        raise ValueError(e)

    def image(self, last_pre):
        """Returns (file_cells, img): values of cells inside the program file
        and values of cells above it (to be written by the init code)."""
        img, file_cells = {}, {}
        for a, (b, k) in self.used.items():
            pre = a <= last_pre
            if b.kind == "code":
                if k < 0:
                    # reserved cell: any value in 33..126 works
                    v = nop_char(a) if pre else 81
                else:
                    v = find_cycle_value(a, b.cells[k], pre)
            else:
                e = b.cells[k]
                if e is None:
                    continue
                v = self.eval_cell(e, k, b)
                assert not pre
            (file_cells if pre else img)[a] = v
        return file_cells, img


def eval_offset(s):
    consts = {"C0": C0, "C1": C1, "C2": C2, "C20": C20, "C21": C21}
    if s in consts:
        return consts[s]
    if s.startswith("0t"):
        return int(s[2:], 3)
    return int(s)


# ------------------------------------------------- initialization (LMAO port)
CONST, PTR, VAR, C20_OR_C21 = range(4)
MODULE_BASE = (82, 33, 71, 48)


class Cell:
    __slots__ = ("type", "value", "dest")

    def __init__(self, t, v=0, dest=None):
        self.type, self.value, self.dest = t, v, dest


def initial_modules():
    m0 = [Cell(CONST, C0), Cell(PTR, dest=(0, 12)), Cell(PTR, dest=(1, 1)), Cell(PTR, dest=(2, 1)),
          Cell(PTR, dest=(3, 1)), Cell(CONST, C1), Cell(VAR, C1),
          Cell(VAR, C2 - 2 * 9 - 2 * 9 * 3 - 2 * 9 * 9 - 2 * 9 * 9 * 3),
          Cell(VAR, C2 - 2 * 9 - 2 * 9 * 3 - 2 * 9 * 9), Cell(VAR, C2 - 2 * 9 - 2 * 9 * 3),
          Cell(VAR, C2 - 2 * 9), Cell(CONST, C2), Cell(VAR, 68), Cell(PTR, dest=(0, 6)), Cell(PTR, dest=(0, 0))]

    def gen(mod, val):
        return [Cell(CONST, C0), Cell(CONST, C1), Cell(C20_OR_C21, C21), Cell(VAR, val), Cell(CONST, C2),
                Cell(PTR, dest=(mod, 3)), Cell(PTR, dest=(mod, 0)), Cell(PTR, dest=(0, 12))]
    return [m0, gen(1, 126), gen(2, 58688), gen(3, 29495)]


def get_register_a_value_for_crazy(source, destination, cur):
    crz = (1, 0, 0, 1, 0, 2, 2, 2, 1)
    for c in (C0, C1, C2, C2 - 1, C2 - 2):
        if crazy(c, source) == destination:
            return c
    result, shift = 0, 1
    for _ in range(10):
        i, j, cv = source % 3, destination % 3, cur % 3
        solution = 4
        if crz[cv + 3 * i] == j:
            solution = cv
        else:
            for k in range(3):
                if crz[k + 3 * i] == j:
                    solution = k
                    break
        if solution > 2:
            return None
        result += solution * shift
        shift *= 3
        source //= 3
        destination //= 3
        cur //= 3
    return result


def count_different_trits(a, b, mask):
    r = 0
    for _ in range(10):
        if mask % 3 != 0 and a % 3 != b % 3:
            r += 1
        a //= 3; b //= 3; mask //= 3
    return r


def get_best_register_a_value_for_crazy(source, destination, cur):
    """returns (value, rotations, crazy_C2_first) or None"""
    value = get_register_a_value_for_crazy(source, destination, cur)
    if value is None:
        return None
    if value in (C0, C1, C2, C2 - 1, C2 - 2):
        return value, 10, 0
    mask = C1 - 1
    min_cost = None
    rotations, c2first = 10, 0
    for i in range(10):
        constant = get_register_a_value_for_crazy(source, destination, cur)
        diff = count_different_trits(constant, cur, C1)
        diff2 = count_different_trits(constant, crazy(C2, cur), C1)
        dnw = count_different_trits(constant, cur, mask)
        dnw2 = count_different_trits(constant, crazy(C2, cur), mask)
        rots = i + (0 if dnw == 0 else 10)
        cost = diff * 9 + rots * 3
        rots2 = i + (0 if dnw2 == 0 else 10)
        cost2 = diff2 * 9 + rots2 * 3 + 2
        if cost == 0:
            cost = 6
        if min_cost is None or cost < min_cost:
            min_cost, rotations, value, c2first = cost, rots, constant, 0
        if cost2 < min_cost:
            min_cost, rotations, value, c2first = cost2, rots2, constant, 1
        cur = rotr(cur)
        if mask > 0:
            mask = rotr(mask) - 1
    return value, rotations, c2first


class InitGen:
    def __init__(self, last_pre):
        self.L = last_pre
        self.a = 58328
        self.dm, self.dp = 0, 8
        self.mods = initial_modules()
        self.out = []

    # -- simulated execution of normalized commands
    def _adv(self):
        if self.dm < 0:
            self.dp = (self.dp + 1) % MEM
            if self.dp == 82:
                self.dm, self.dp = 0, 0
        else:
            assert self.dp + 1 < len(self.mods[self.dm]), "ran out of module"
            self.dp += 1

    def add(self, code):
        for ch in code:
            self.out.append(ch)
            if ch == "o":
                self._adv()
            elif ch == "j":
                if self.dm >= 0:
                    cell = self.mods[self.dm][self.dp]
                    if cell.type != PTR:
                        self.dp = (cell.value + 1) % MEM
                        self.dm = -1
                    else:
                        self.dm, self.dp = cell.dest
                else:
                    if self.dp >= self.L:
                        assert self.L % 2 == self.dp % 2, "branch to C1-81"
                        self.dm, self.dp = 0, 0
                    elif self.dp == 1:
                        self.dp = ord("P") + 1
                    else:
                        raise AssertionError("branch to unknown destination")
            elif ch == "p":
                if self.dm >= 0:
                    cell = self.mods[self.dm][self.dp]
                    assert cell.type not in (PTR, CONST), "crazy on const/ptr cell"
                    if cell.type == C20_OR_C21:
                        assert self.a in (C0, C1), "invalid crazy on C20/C21 cell"
                    cell.value = crazy(self.a, cell.value)
                    self.a = cell.value
                else:
                    assert self.dp >= self.L, "write into preinitialized cell"
                    self.a = crazy(self.a, 81 if self.L % 2 == self.dp % 2 else C1 - 81)
                self._adv()
            elif ch == "*":
                assert self.dm >= 0
                cell = self.mods[self.dm][self.dp]
                assert cell.type not in (PTR, C20_OR_C21)
                if cell.type == CONST:
                    assert cell.value in (C0, C1, C2)
                cell.value = rotr(cell.value)
                self.a = cell.value
                self._adv()
            else:
                raise ValueError(ch)

    def cell(self, m, p):
        return self.mods[m][p]

    # -- D register navigation
    def set_dreg(self, tm, tp):
        if self.dm < 0:
            if self.dp >= self.L:
                if self.L % 2 != self.dp % 2:
                    self.add("o")
                self.add("j")
            elif self.dp <= 1:
                if self.dp == 0:
                    self.add("o")
                self.add("jo")
            else:
                raise AssertionError("set_dreg: unsupported position")
            return self.set_dreg(tm, tp)
        if self.dm == tm:
            while True:
                if self.dp == tp:
                    return
                c = self.cell(self.dm, self.dp)
                if c.type == PTR and c.dest[0] == tm:
                    if self.dp < c.dest[1] <= tp:
                        self.add("j"); continue
                    if c.dest[1] <= tp < self.dp:
                        self.add("j"); continue
                self.add("o")
        if self.dm == 0:
            start = self.dp
            while True:
                c = self.cell(self.dm, self.dp)
                if c.type == PTR:
                    if c.dest[0] == tm:
                        self.add("j"); break
                    if len(self.mods[self.dm]) == self.dp + 1:
                        self.add("j")
                        if self.dp == start:
                            break
                        continue
                self.add("o")
                if self.dp == start:
                    break
            assert self.dm == tm
            return self.set_dreg(tm, tp)
        # from module 1..3: walk to its pointer back to module 0
        while self.dm != 0:
            c = self.cell(self.dm, self.dp)
            if c.type == PTR and c.dest[0] == 0:
                self.add("j"); break
            self.add("o")
        return self.set_dreg(tm, tp)

    @staticmethod
    def module_for(target):
        return None  # replaced below (needs L)

    def mod_for(self, target):
        if target <= 161:
            return 3
        if target <= self.L:
            return 1
        return 2

    def load_constant(self, constant, mod, rotations, c2first):
        if constant == C1:
            self.set_dreg(1, 1); self.add("*"); return
        if constant == C2:
            self.set_dreg(1, 4); self.add("*"); return
        if constant == C0:
            self.set_dreg(0, 0); self.add("*"); return
        if constant in (C2 - 1, C2 - 2):
            if constant == C2 - 1:
                self.set_dreg(0, 0)
            else:
                self.set_dreg(1, 1)
            self.add("*")
            self.set_dreg(1, 2)
            self.add("p")
            return
        old = self.cell(mod, 3).value
        if constant == old and rotations == 0:
            for _ in range(2):
                self.set_dreg(mod, 4); self.add("*")
                self.set_dreg(mod, 3); self.add("p")
            return
        c2_out = c2first
        cur_const = constant
        while rotations > 10:
            self.set_dreg(mod, 3); self.add("*")
            rotations -= 1
        for _ in range(rotations, 10):
            cur_const = rotr(cur_const)
        i = 10 - rotations
        while i < 11:
            c2_begin = 0
            current_cell = self.cell(mod, 3).value
            if c2_out:
                current_cell = crazy(C2, current_cell)
            cur_bit = current_cell % 3
            gen_bit = cur_const % 3
            cur_const = rotr(cur_const)
            use_p = 2
            if (cur_bit == 0 and gen_bit in (1, 2)) or (cur_bit == 1 and gen_bit == 2) or (cur_bit == 2 and gen_bit == 1):
                use_p = 0
            elif (cur_bit == 1 and gen_bit == 0) or (cur_bit == 2 and gen_bit == 0):
                use_p = 1
            if use_p != 2:
                if (cur_bit == 0 and gen_bit == 1) or (cur_bit == 2 and gen_bit == 0):
                    c2_begin = 1
                if (cur_bit == 2 and gen_bit == 1) or (cur_bit == 1 and gen_bit == 2):
                    c2_begin = c2_out
                if c2_begin:
                    c2_out = 0 if c2_out else 1
                if c2_out:
                    self.set_dreg(mod, 4); self.add("*")
                    self.set_dreg(mod, 3); self.add("p")
                    c2_out = 0
                self.set_dreg(mod, 0 if use_p == 1 else 1)
                self.add("*")
                self.set_dreg(mod, 2); self.add("p")
                self.set_dreg(mod, 3); self.add("p")
            if cur_bit != gen_bit and not c2_begin:
                c2_out = 1
            if i < 10:
                self.set_dreg(mod, 3); self.add("*")
            else:
                break
            i += 1
        if c2_out:
            self.set_dreg(mod, 4); self.add("*")
            self.set_dreg(mod, 3); self.add("p")

    def increment_destination_by_9(self):
        old = self.cell(0, 12).value
        self.set_dreg(0, 5); self.add("*")
        self.set_dreg(0, 6); self.add("p")
        self.set_dreg(0, 11); self.add("*")
        self.set_dreg(0, 12); self.add("p")
        self.set_dreg(0, 6); self.add("p")
        overflow = 0
        if (old + 9) // 27 > old // 27:
            overflow = 1
            if (old + 9) // 81 > old // 81:
                overflow = 2
                if (old + 9) // 243 > old // 243:
                    overflow = 3
                    if (old + 9) // 729 > old // 729:
                        raise AssertionError("carry not detected correctly")
        self.set_dreg(0, 7 + 3 - overflow); self.add("p")
        self.set_dreg(0, 12); self.add("p")

    def _new_destination_needed(self, target):
        dest = self.cell(0, 12).value
        return dest + 1 > target or dest + 1 + 18 <= target or dest // 729 < (dest + 9) // 729

    def clone(self):
        g = InitGen.__new__(InitGen)
        g.L, g.a, g.dm, g.dp = self.L, self.a, self.dm, self.dp
        g.mods = [[Cell(c.type, c.value, c.dest) for c in m] for m in self.mods]
        g.out = []
        return g

    def _set_destination(self, target, md):
        if self._new_destination_needed(target):
            best = get_best_register_a_value_for_crazy(self.cell(0, 12).value, target - 1,
                                                       self.cell(md, 3).value)
            if best is None:
                self.set_dreg(1, 1); self.add("*")
                self.set_dreg(0, 12); self.add("p")
                self.set_dreg(0, 12); self.add("p")
                best = get_best_register_a_value_for_crazy(self.cell(0, 12).value, target - 1,
                                                           self.cell(md, 3).value)
                assert best is not None
            constant, rots, c2 = best
            self.load_constant(constant, md, rots, c2)
            self.set_dreg(0, 12); self.add("p")
        elif self.cell(0, 12).value + 1 + 9 <= target:
            self.increment_destination_by_9()

    def _goto_destination_cell(self, target):
        self.set_dreg(0, 12)
        self.add("j")
        assert self.dm < 0
        while self.dp != target:
            self.add("o")

    def _init_word(self, pos, value, md, mv):
        old = 81 if pos % 2 == self.L % 2 else C1 - 81
        if old == value:
            return
        self._set_destination(pos, md)
        best = get_best_register_a_value_for_crazy(old, value, self.cell(mv, 3).value)
        if best is None:
            self.set_dreg(0, 0); self.add("*")
            self._goto_destination_cell(pos)
            self.add("p")
            old = C1
            best = get_best_register_a_value_for_crazy(old, value, self.cell(mv, 3).value)
            assert best is not None
        constant, rots, c2 = best
        self.load_constant(constant, mv, rots, c2)
        self._goto_destination_cell(pos)
        self.add("p")

    def init_word(self, pos, value):
        """Emit code that writes value into cell pos.  All three constant
        generation modules are tried (for the destination address and for the
        value) and the shortest variant is used."""
        assert pos > self.L
        best = None
        mds = (1, 2, 3) if self._new_destination_needed(pos) else (1,)
        for md in mds:
            for mv in (1, 2, 3):
                g = self.clone()
                g._init_word(pos, value, md, mv)
                if best is None or len(g.out) < best[0]:
                    best = (len(g.out), md, mv)
        self._init_word(pos, value, best[1], best[2])

    def jump_to_entry(self, entry):
        best = None
        for md in (1, 2, 3):
            g = self.clone()
            g._set_destination(entry, md)
            if best is None or len(g.out) < best[0]:
                best = (len(g.out), md)
        self._set_destination(entry, best[1])
        self._goto_destination_cell(entry)


def denormalize(code, offset):
    op = {"o": 68, "j": 40, "p": 62, "*": 39, "i": 4, "<": 5, "/": 23, "v": 81}
    out = []
    for k, ch in enumerate(code):
        c = offset + k
        v = (op[ch] + 94 - c % 94) % 94
        if v < 33:
            v += 94
        out.append(chr(v))
    return "".join(out)


def build(prog, last_pre, code_lo):
    """Returns (malbolge_code or None, init_code_length, img, file_cells)."""
    prog.allocate(code_lo, last_pre)
    file_cells, img = prog.image(last_pre)
    gen = InitGen(last_pre)
    for a in sorted(img):
        gen.init_word(a, img[a])
    gen.jump_to_entry(prog.addr("ENTRY"))
    norm = INIT_BLOB + "".join(gen.out) + "i"
    if len(norm) > code_lo:
        return None, len(norm), img, file_cells
    norm = norm + "o" * (last_pre - 1 - len(norm))
    code = list(INIT_BLOB + denormalize(norm[len(INIT_BLOB):], len(INIT_BLOB)) + "RQ")
    assert len(code) == last_pre + 1
    for a, v in file_cells.items():
        assert len(INIT_BLOB) + len(gen.out) + 1 <= a <= last_pre - 2
        code[a] = chr(v)
    return "".join(code), len(INIT_BLOB) + len(gen.out) + 1, img, file_cells


# ------------------------------------------------------------------ simulator
def simulate_init(code, final_jump, steps_limit):
    """Run the program until the final 'i' (at address final_jump) has executed."""
    mem = [ord(ch) for ch in code]
    for k, v in enumerate(mem):
        assert decode(v, k) in "ji*p</vo", "invalid char at %d" % k
    while len(mem) < MEM:
        mem.append(crazy(mem[-1], mem[-2]))
    a = c = d = 0
    for _ in range(steps_limit):
        op = decode(mem[c], c)
        if op == "j":
            d = mem[d]
        elif op == "i":
            last = c == final_jump
            c = mem[d]
            mem[c] = xl2(mem[c])
            if last:
                return mem, a, (c + 1) % MEM, (d + 1) % MEM
            c = (c + 1) % MEM
            d = (d + 1) % MEM
            continue
        elif op == "*":
            mem[d] = rotr(mem[d]); a = mem[d]
        elif op == "p":
            mem[d] = crazy(a, mem[d]); a = mem[d]
        elif op in "</v":
            raise AssertionError("unexpected I/O during init at %d" % c)
        mem[c] = xl2(mem[c])
        c = (c + 1) % MEM
        d = (d + 1) % MEM
    raise AssertionError("init did not finish")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--map", help="write a memory map (labels -> addresses)")
    args = ap.parse_args()
    prog = Program(parse(open(args.input).read()))

    # the program file ends with the magic pair "RQ" at last_pre-1, last_pre
    # (it makes the crazy-filled memory above alternate 81 / C1-81); both
    # characters must be valid Malbolge instructions at their positions.
    def valid_last_pre(n):
        return decode(ord("R"), n - 1) in "ji*p</vo" and decode(ord("Q"), n) in "ji*p</vo"

    def next_valid(n):
        while not valid_last_pre(n):
            n += 1
        return n

    def prev_valid(n):
        while not valid_last_pre(n):
            n -= 1
        return n

    fixed = [eval_offset(b.offset) for b in prog.blocks if b.offset is not None]
    data_cells = sum(len(b.cells) for b in prog.blocks if b.kind == "data" and b.offset is None)
    code_cells = sum(len(b.cells) + 1 for b in prog.blocks if b.kind == "code" and b.offset is None
                     and not any(c[0] == "Nop" for c in b.cells))  # estimate only
    l_hi = (min(fixed) - 2) if fixed else MEM - data_cells - 200

    # 1. how wide must the code area (inside the program file) be?
    last_pre = prev_valid(l_hi)
    width = 2 * code_cells + 50
    while True:
        try:
            prog.allocate(last_pre - 1 - width, last_pre)
            break
        except MemoryError:
            width = int(width * 1.3) + 10
            if width > last_pre - len(INIT_BLOB):
                sys.exit("internal error: code blocks do not fit into the program file")
    width += 188  # placement depends on the address mod 94: leave some slack
    # 2. generate with the largest possible file, then shrink the file
    print("data cells %d, code cells %d, file end %d, code area %d" % (data_cells, code_cells, last_pre, width),
          file=sys.stderr)
    code, length, img, file_cells = build(prog, last_pre, last_pre - 1 - width)
    if code is None:
        sys.exit("program too large: initialization needs %d cells, only %d available"
                 % (length, last_pre - 1 - width))
    print("init code %d chars, shrinking the file" % length, file=sys.stderr)
    # one attempt only: every build is slow
    trial = next_valid(length + width + 400)
    if trial < last_pre:
        try:
            res = build(prog, trial, trial - 1 - width)
        except MemoryError:
            res = (None,)
        if res[0] is not None:
            last_pre = trial
            code, length, img, file_cells = res
    prog.allocate(last_pre - 1 - width, last_pre)  # final allocation (for the map)

    entry = prog.addr("ENTRY")
    mem, a, c, d = simulate_init(code, length - 1, 10 ** 7)
    # the final jump into the program encrypts the cell before the first
    # executed code cell (a reserved cell), so compare it before encryption
    jumped = (c - 1) % MEM
    want = dict(img)
    want.update(file_cells)
    bad = [x for x in want if (mem[x] if x != jumped else XLAT2.index(chr(mem[x])) + 33) != want[x]]
    assert not bad, "init verification failed at %s" % bad[:10]
    assert d == (entry + 1) % MEM, (d, entry)
    with open(args.output, "w") as f:
        for k in range(0, len(code), 100):
            f.write(code[k:k + 100] + "\n")
    if args.map:
        with open(args.map, "w") as f:
            for name in sorted(prog.labels, key=prog.addr):
                b, _ = prog.labels[name]
                f.write("%5d %s %s\n" % (prog.addr(name), b.kind, name))
    print("program cells: %d, initialized cells: %d, init code: %d chars, file: %d chars"
          % (len(prog.used), len(img), length, len(code)), file=sys.stderr)


if __name__ == "__main__":
    main()
