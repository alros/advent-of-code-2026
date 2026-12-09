#!/usr/bin/env python3
"""A small INTERCAL interpreter (INTERCAL-72 statements plus COME FROM, C-INTERCAL I/O rules).

usage: intercal.py [-t] program.i [more.i ...] < input

Several source files are concatenated, like `ick prog.i syslib.i`. -t traces statements to
stderr.

Semantics follow C-INTERCAL where it matters:
- whitespace is insignificant; a statement starts at an optional (label) followed by DO, PLEASE
  or PLEASE DO, optionally NOT / N'T, optionally %n (chance of execution).
- 16-bit (onespot . and tail ,) and 32-bit (twospot : and hybrid ;) variables; constants #n
  are 16-bit. Mingle $ (also c/ and the cent sign) and select ~; unary & V ? applied after the
  spot/mesh of an operand (.&1, #V3) or right after an opening spark/rabbit-ears (to the
  whole group). Unary ops combine bit i with bit i+1, the top bit with bit 0, at the width of
  the operand. ! is shorthand for '.
- character I/O on arrays is the Turing tape: WRITE IN stores (c - last) % 256 per character
  (256 at EOF); READ OUT prints bitreverse8(last - x), where last is the previous pre-reversal
  value.
- WRITE IN of a number reads a line of digits spelled out in English (ONE TWO = 12); READ OUT
  of a number prints Roman numerals (thousands as a line of underscores above).
- NEXT stack limit 80, RESUME #0 is an error, RESUME past the stack bottom ends the program.
- politeness is checked: fewer than 1/5 or more than 1/3 PLEASE statements is an error.
- an unparseable statement is an error when executed (its text is printed), like E000.
"""
import random
import re
import sys

M16, M32 = 0xFFFF, 0xFFFFFFFF


class IntercalError(Exception):
    def __init__(self, code, msg, line=None):
        super().__init__(f"ICL{code:03d}I {msg}")
        self.code, self.msg, self.line = code, msg, line


# ---------------------------------------------------------------- bit operators

def mingle(a, b):
    if a > M16 or b > M16:
        raise IntercalError(533, "YOU WANTED MAYBE WE SHOULD IMPLEMENT 64-BIT VARIABLES?")
    r = 0
    for i in range(16):
        r |= ((a >> i) & 1) << (2 * i + 1) | ((b >> i) & 1) << (2 * i)
    return r


def select(a, b):
    r, k = 0, 0
    while b:
        if b & 1:
            r |= (a & 1) << k
            k += 1
        a >>= 1
        b >>= 1
    return r


def unary(op, v, w):
    mask = M16 if w == 16 else M32
    rot = (v >> 1) | ((v & 1) << (w - 1))
    if op == '&':
        return v & rot & mask
    if op == 'V':
        return (v | rot) & mask
    return (v ^ rot) & mask


# ---------------------------------------------------------------- expressions

class Parser:
    """Recursive descent over whitespace-free statement text."""

    def __init__(self, s):
        self.s, self.i = s, 0
        self.closers = []      # open sparks / rabbit-ears, innermost last

    def peek(self, n=1):
        return self.s[self.i:self.i + n]

    def eat(self, t):
        if self.s.startswith(t, self.i):
            self.i += len(t)
            return True
        return False

    def need(self, t):
        if not self.eat(t):
            raise SyntaxError(f"expected {t!r} at {self.s[self.i:]!r}")

    def number(self):
        m = re.match(r'\d+', self.s[self.i:])
        if not m:
            raise SyntaxError(f"number expected at {self.s[self.i:]!r}")
        self.i += m.end()
        return int(m.group())

    def at_end(self):
        return self.i >= len(self.s)

    def unary_op(self):
        c = self.peek()
        if c in ('&', 'V', '?'):
            self.i += 1
            return c
        return None

    # A variable reference: ('.', n), (':', n), (',', n, subs), (';', n, subs)
    def variable(self, allow_sub=True):
        c = self.peek()
        if c not in '.:,;':
            raise SyntaxError(f"variable expected at {self.s[self.i:]!r}")
        self.i += 1
        n = self.number()
        if c in ',;' and allow_sub and self.eat('SUB'):
            subs = []
            while self.starts_operand():
                subs.append(self.operand())
            if not subs:
                raise SyntaxError("SUB without subscripts")
            return (c, n, subs)
        return (c, n, None) if c in ',;' else (c, n)

    def starts_operand(self):
        c = self.peek()
        if self.closers and c == self.closers[-1]:
            return False       # it closes the current group
        return c in ('.', ':', ',', ';', '#', "'", '"', '!')

    def operand(self, closer=None):
        """One operand (no binary operator), returns (fn, width)."""
        c = self.peek()
        if c in ("'", '"', '!'):
            if c == '!':
                # !n is '.n : a spark followed by a onespot
                self.i += 1
                self.s = self.s[:self.i] + '.' + self.s[self.i:]
                c = "'"
            else:
                self.i += 1
            op = self.unary_op()
            self.closers.append(c)
            fn, w = self.expr(closer=c)
            self.closers.pop()
            self.need(c)
            if op:
                return (lambda e, fn=fn, op=op, w=w: unary(op, fn(e), w)), w
            return fn, w
        if c == '#':
            self.i += 1
            op = self.unary_op()
            v = self.number()
            if v > M16:
                raise SyntaxError("constant too big")
            if op:
                v = unary(op, v, 16)
            return (lambda e, v=v: v), 16
        if c in '.:,;':
            op = None
            if self.s[self.i + 1:self.i + 2] in ('&', 'V', '?'):
                op = self.s[self.i + 1]
                # remove the operator so variable() can parse the name
                self.s = self.s[:self.i + 1] + self.s[self.i + 2:]
            ref = self.variable()
            w = 16 if c in '.,' else 32
            if c in ',;' and ref[2] is None:
                raise SyntaxError("array used as a value")
            fn = make_getter(ref)
            if op:
                return (lambda e, fn=fn, op=op, w=w: unary(op, fn(e), w)), w
            return fn, w
        raise SyntaxError(f"operand expected at {self.s[self.i:]!r}")

    def expr(self, closer=None):
        left, lw = self.operand(closer)
        # binary operators: mingle ($, c/, cent) and select (~), grouped to the right
        if self.eat('$') or self.eat('c/') or self.eat('¢'):
            right, _ = self.expr(closer)
            return (lambda e, l=left, r=right: mingle(l(e), r(e))), 32
        if self.eat('~'):
            right, rw = self.expr(closer)
            return (lambda e, l=left, r=right: select(l(e), r(e))), rw
        return left, lw


def make_getter(ref):
    kind = ref[0]
    if kind in '.:':
        key = ref

        def get(e):
            return e.scalars.get(key, 0)
        return get
    key = (kind, ref[1])
    subs = [s for s, _ in ref[2]]

    def get_el(e):
        return e.array_get(key, [s(e) for s in subs])
    return get_el


# ---------------------------------------------------------------- statements

GERUNDS = {
    'CALCULATING': 'calc', 'NEXTING': 'next', 'FORGETTING': 'forget', 'RESUMING': 'resume',
    'STASHING': 'stash', 'RETRIEVING': 'retrieve', 'IGNORING': 'ignore',
    'REMEMBERING': 'remember', 'ABSTAINING': 'abstain', 'REINSTATING': 'reinstate',
    'READINGOUT': 'readout', 'WRITINGIN': 'writein', 'COMINGFROM': 'comefrom',
}

STMT_START = re.compile(r"(\(\d+\))?(PLEASEDO|PLEASE|DO)")


class Stmt:
    def __init__(self, label, polite, enabled, chance, text, lineno):
        self.label, self.polite, self.enabled = label, polite, enabled
        self.chance, self.text, self.lineno = chance, text, lineno
        self.kind, self.args, self.error = 'bad', None, None


def split_statements(src):
    """Return Stmt list. Whitespace is removed (line numbers kept for messages)."""
    chars, lines = [], []
    lineno = 1
    for ch in src:
        if ch == '\n':
            lineno += 1
        if ch.isspace():
            continue
        chars.append(ch)
        lines.append(lineno)
    s = ''.join(chars)
    starts = []
    for m in STMT_START.finditer(s):
        lab = m.group(1)
        if not lab and s.startswith('READOUT', m.start() - 3):
            continue      # the DO inside READ OUT
        if lab and (s.endswith('FROM', 0, m.start()) or s.endswith('REINSTATE', 0, m.start())):
            # "ABSTAIN FROM (1) DO ..." : the label is the previous statement's operand
            starts.append((m.start() + len(lab), None, m.group(2), m.end()))
        else:
            starts.append((m.start(), lab, m.group(2), m.end()))
    stmts = []
    for k, (_, lab, ident, mend) in enumerate(starts):
        end = starts[k + 1][0] if k + 1 < len(starts) else len(s)
        label = int(lab[1:-1]) if lab else None
        m = type('M', (), {'group': lambda self, i, ident=ident: ident,
                           'end': lambda self, mend=mend: mend,
                           'start': lambda self, k=k: starts[k][0]})()
        polite = m.group(2).startswith('PLEASE')
        rest = s[m.end():end]
        enabled = True
        for neg in ('NOT', "N'T"):
            if rest.startswith(neg):
                rest = rest[len(neg):]
                enabled = False
                break
        chance = 100
        cm = re.match(r'%(\d+)', rest)
        if cm:
            chance = int(cm.group(1))
            rest = rest[cm.end():]
        stmts.append(Stmt(label, polite, enabled, chance, rest, lines[m.start()]))
    return stmts


def parse_stmt(st):
    t = st.text
    try:
        if t.startswith('ABSTAINFROM') or t.startswith('REINSTATE'):
            kw = 'ABSTAINFROM' if t.startswith('ABSTAINFROM') else 'REINSTATE'
            st.kind = 'abstain' if kw == 'ABSTAINFROM' else 'reinstate'
            body = t[len(kw):]
            m = re.fullmatch(r'\((\d+)\)', body)
            if m:
                st.args = ('label', int(m.group(1)))
            else:
                gs = []
                for g in body.split('+'):
                    if g not in GERUNDS:
                        raise SyntaxError("bad gerund " + g)
                    gs.append(GERUNDS[g])
                    if g == 'CALCULATING':
                        gs.append('dim')
                st.args = ('gerund', gs)
            return
        m = re.fullmatch(r'\((\d+)\)NEXT', t)
        if m:
            st.kind, st.args = 'next', int(m.group(1))
            return
        m = re.fullmatch(r'COMEFROM\((\d+)\)', t)
        if m:
            st.kind, st.args = 'comefrom', int(m.group(1))
            return
        if t == 'GIVEUP':
            st.kind = 'giveup'
            return
        for kw, kind in (('FORGET', 'forget'), ('RESUME', 'resume')):
            if t.startswith(kw):
                p = Parser(t[len(kw):])
                fn, _ = p.expr()
                if not p.at_end():
                    raise SyntaxError("junk")
                st.kind, st.args = kind, fn
                return
        for kw, kind in (('STASH', 'stash'), ('RETRIEVE', 'retrieve'), ('IGNORE', 'ignore'),
                         ('REMEMBER', 'remember'), ('WRITEIN', 'writein'),
                         ('READOUT', 'readout')):
            if t.startswith(kw):
                p = Parser(t[len(kw):])
                items = []
                while True:
                    if kind == 'readout':
                        if p.peek() in '.:,;':
                            # array without SUB prints the whole array
                            save = p.i
                            ref = p.variable()
                            if ref[0] in ',;' and ref[2] is not None:
                                p.i = save
                                fn, _ = p.operand()
                                items.append(('val', fn))
                            elif ref[0] in ',;':
                                items.append(('arr', (ref[0], ref[1])))
                            else:
                                items.append(('val', make_getter(ref), ref))
                        else:
                            fn, _ = p.operand()
                            items.append(('val', fn))
                    elif kind == 'writein':
                        ref = p.variable()
                        items.append(ref)
                    else:
                        ref = p.variable(allow_sub=False)
                        items.append((ref[0], ref[1]))
                    if not p.eat('+'):
                        break
                if not p.at_end():
                    raise SyntaxError("junk after list")
                st.kind, st.args = kind, items
                return
        if '<-' in t:
            lhs, rhs = t.split('<-', 1)
            p = Parser(lhs)
            ref = p.variable()
            if not p.at_end():
                raise SyntaxError("bad lhs")
            p = Parser(rhs)
            if ref[0] in ',;' and ref[2] is None:
                dims = [p.expr()[0]]
                while p.eat('BY'):
                    dims.append(p.expr()[0])
                st.kind, st.args = 'dim', ((ref[0], ref[1]), dims)
            else:
                fn, _ = p.expr()
                st.kind, st.args = 'calc', (ref, fn)
            if not p.at_end():
                raise SyntaxError(f"junk after expression: {p.s[p.i:]!r}")
            return
        raise SyntaxError("unknown statement")
    except SyntaxError as ex:
        st.kind, st.error = 'bad', str(ex)


# ---------------------------------------------------------------- runtime

ROMAN = [(1000, 'M'), (900, 'CM'), (500, 'D'), (400, 'CD'), (100, 'C'), (90, 'XC'),
         (50, 'L'), (40, 'XL'), (10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')]
DIGITS = ['ZERO', 'ONE', 'TWO', 'THREE', 'FOUR', 'FIVE', 'SIX', 'SEVEN', 'EIGHT', 'NINE']


def roman(n):
    if n == 0:
        return '_\n\n'
    out = ''
    for v, s in ROMAN:
        while n >= v:
            out += s
            n -= v
    return out


def butchered_roman(n):
    hi, lo = divmod(n, 1000)
    top, bottom = '', ''
    if hi:
        h = roman(hi) if hi < 4000 else str(hi)
        top, bottom = '_' * len(h), h
    if lo or not hi:
        bottom += roman(lo) if lo else ('' if hi else '_')
    return (top + '\n' if top else '\n') + bottom + '\n'


class Machine:
    def __init__(self, stmts, trace=False, out=None, inp=None):
        self.stmts = stmts
        self.trace = trace
        self.out = out or sys.stdout.buffer
        self.inp = inp or sys.stdin.buffer
        self.labels = {}
        for k, st in enumerate(stmts):
            if st.label is not None:
                if st.label in self.labels:
                    raise IntercalError(182, f"YOU MUST LIKE THIS LABEL A LOT! ({st.label})")
                self.labels[st.label] = k
        self.comefrom = {}
        for k, st in enumerate(stmts):
            if st.kind == 'comefrom':
                if st.args not in self.labels:
                    raise IntercalError(444, "IT CAME FROM BEYOND SPACE")
                if st.args in self.comefrom:
                    raise IntercalError(555, "FLOW DIAGRAM IS EXCESSIVELY CONNECTED")
                self.comefrom[st.args] = k
            if st.kind == 'next' and st.args not in self.labels:
                raise IntercalError(129, f"PROGRAM HAS GOTTEN LOST (label {st.args})")
        self.scalars = {}
        self.arrays = {}          # key -> (dims, flat list)
        self.stashes = {}
        self.ignored = set()
        self.nexts = []
        self.lastin = 0
        self.lastout = 0

    # arrays
    def index(self, key, subs):
        if key not in self.arrays:
            raise IntercalError(200, "NOTHING VENTURED, NOTHING GAINED (array not dimensioned)")
        dims, data = self.arrays[key]
        if len(subs) != len(dims):
            raise IntercalError(241, "VARIABLES MAY NOT BE STORED IN WEST HYPERSPACE")
        k = 0
        for s, d in zip(subs, dims):
            if not 1 <= s <= d:
                raise IntercalError(241, "VARIABLES MAY NOT BE STORED IN WEST HYPERSPACE")
            k = k * d + (s - 1)
        return data, k

    def array_get(self, key, subs):
        data, k = self.index(key, subs)
        return data[k]

    def store(self, ref, value):
        limit = M16 if ref[0] in '.,' else M32
        if value > limit:
            raise IntercalError(275, "DON'T BYTE OFF MORE THAN YOU CAN CHEW")
        if ref[0] in '.:':
            if ref not in self.ignored:
                self.scalars[ref] = value
        else:
            key = (ref[0], ref[1])
            data, k = self.index(key, [s(self) for s, _ in ref[2]])
            if key not in self.ignored:
                data[k] = value

    def varkey(self, ref):
        return ref if ref[0] in '.:' else (ref[0], ref[1])

    def read_digits(self):
        line = self.inp.readline()
        if not line:
            raise IntercalError(562, "I DO NOT COMPUTE")
        words = line.decode('ascii', 'replace').split()
        names = {w: i for i, w in enumerate(DIGITS)}
        names['OH'] = 0
        names['NINER'] = 9
        if not words:
            raise IntercalError(579, "WHAT BASE AND/OR LANGUAGE INCLUDES " + line.decode())
        v = 0
        for w in words:
            if w.upper() not in names:
                raise IntercalError(579, "WHAT BASE AND/OR LANGUAGE INCLUDES " + w)
            v = v * 10 + names[w.upper()]
        return v

    def run(self):
        stmts = self.stmts
        n = len(stmts)
        pc = 0
        abstain_kind = {}
        while True:
            if pc >= n:
                raise IntercalError(633, "PROGRAM FELL OFF THE EDGE")
            st = stmts[pc]
            nxt = pc + 1
            if st.enabled and (st.chance >= 100 or random.randrange(100) < st.chance):
                if self.trace:
                    print(f"[{st.lineno}] {st.text}", file=sys.stderr)
                kind = st.kind
                if kind == 'calc':
                    ref, fn = st.args
                    self.store(ref, fn(self))
                elif kind == 'next':
                    if len(self.nexts) >= 80:
                        raise IntercalError(123, "PROGRAM HAS DISAPPEARED INTO THE BLACK LAGOON")
                    self.nexts.append(nxt)
                    nxt = self.labels[st.args]
                elif kind == 'resume':
                    v = st.args(self)
                    if v == 0:
                        raise IntercalError(621, "ERROR TYPE 621 ENCOUNTERED")
                    if v > len(self.nexts):
                        raise IntercalError(632, "THE NEXT STACK RUPTURES. ALL DIE. OH, THE EMBARRASSMENT!")
                    for _ in range(v):
                        nxt = self.nexts.pop()
                elif kind == 'forget':
                    v = st.args(self)
                    del self.nexts[max(0, len(self.nexts) - v):]
                elif kind == 'dim':
                    key, dims = st.args
                    ds = [d(self) for d in dims]
                    if any(d == 0 for d in ds):
                        raise IntercalError(240, "ERROR HANDLER PRINTED SNIDE REMARK")
                    if key not in self.ignored:
                        size = 1
                        for d in ds:
                            size *= d
                        self.arrays[key] = (ds, [0] * size)
                elif kind == 'stash':
                    for key in st.args:
                        k = key if key[0] in '.:' else key
                        if key[0] in '.:':
                            val = self.scalars.get(key, 0)
                        else:
                            a = self.arrays.get(key)
                            val = None if a is None else (list(a[0]), list(a[1]))
                        self.stashes.setdefault(k, []).append(val)
                elif kind == 'retrieve':
                    for key in st.args:
                        stack = self.stashes.get(key)
                        if not stack:
                            raise IntercalError(436, "THROW STICK BEFORE RETRIEVING!")
                        val = stack.pop()
                        if key in self.ignored:
                            continue
                        if key[0] in '.:':
                            self.scalars[key] = val
                        elif val is None:
                            self.arrays.pop(key, None)
                        else:
                            self.arrays[key] = val
                elif kind == 'ignore':
                    self.ignored.update(st.args)
                elif kind == 'remember':
                    self.ignored.difference_update(st.args)
                elif kind in ('abstain', 'reinstate'):
                    on = kind == 'reinstate'
                    mode, what = st.args
                    if mode == 'label':
                        if what not in self.labels:
                            raise IntercalError(139, "I WASN'T PLANNING TO GO THERE ANYWAY")
                        stmts[self.labels[what]].enabled = on
                    else:
                        for s2 in stmts:
                            if s2.kind in what and s2.kind != 'giveup':
                                s2.enabled = on
                elif kind == 'giveup':
                    self.out.flush()
                    return
                elif kind == 'writein':
                    for ref in st.args:
                        if ref[0] in ',;' and ref[2] is None:
                            key = (ref[0], ref[1])
                            if key not in self.arrays:
                                raise IntercalError(200, "NOTHING VENTURED, NOTHING GAINED")
                            dims, data = self.arrays[key]
                            if len(dims) != 1:
                                raise IntercalError(241, "VARIABLES MAY NOT BE STORED IN WEST HYPERSPACE")
                            for i in range(len(data)):
                                b = self.inp.read(1)
                                if not b:
                                    v = 256
                                    c = -1
                                else:
                                    c = b[0]
                                    v = (c - self.lastin) % 256
                                self.lastin = c
                                if key not in self.ignored:
                                    data[i] = v
                        else:
                            self.store(ref, self.read_digits())
                elif kind == 'readout':
                    for item in st.args:
                        if item[0] == 'arr':
                            key = item[1]
                            if key not in self.arrays:
                                raise IntercalError(200, "NOTHING VENTURED, NOTHING GAINED")
                            dims, data = self.arrays[key]
                            bs = bytearray()
                            for x in data:
                                c = (self.lastout - x) & M32
                                self.lastout = c
                                c &= 0xFF
                                c = int(f'{c:08b}'[::-1], 2)
                                bs.append(c)
                            self.out.write(bytes(bs))
                        else:
                            self.out.write(butchered_roman(item[1](self)).encode())
                elif kind == 'comefrom':
                    pass
                else:
                    raise IntercalError(0, st.text)
            # COME FROM: after the statement labelled L, go to the COME FROM (unless abstained)
            if st.label is not None and st.label in self.comefrom and st.kind not in ('next', 'resume'):
                cf = stmts[self.comefrom[st.label]]
                if cf.enabled:
                    nxt = self.comefrom[st.label] + 1
            pc = nxt


def load(paths):
    stmts = []
    for p in paths:
        with open(p, encoding='latin-1') as f:
            stmts.extend(split_statements(f.read()))
    for st in stmts:
        parse_stmt(st)
    total = len(stmts)
    polite = sum(st.polite for st in stmts)
    if total >= 3:
        if polite == 0 or total // polite > 5:
            raise IntercalError(79, f"PROGRAMMER IS INSUFFICIENTLY POLITE ({polite}/{total})")
        if total // polite < 3:
            raise IntercalError(99, f"PROGRAMMER IS OVERLY POLITE ({polite}/{total})")
    return stmts


def main():
    args = sys.argv[1:]
    trace = False
    if args and args[0] == '-t':
        trace = True
        args = args[1:]
    if not args:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    try:
        m = Machine(load(args), trace=trace)
        m.run()
    except IntercalError as ex:
        sys.stdout.flush()
        print(f"\n{ex}", file=sys.stderr)
        sys.exit(1)
    finally:
        sys.stdout.flush()


if __name__ == '__main__':
    main()
