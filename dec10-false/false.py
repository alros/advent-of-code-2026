#!/usr/bin/env python3
"""A FALSE interpreter (Wouter van Oortmerssen, 1993) in Python, stdlib only.

    python3 false.py [-t] program.f  < input

Dialect: integers are unbounded (Python ints) instead of 32-bit, so FALSE's arithmetic and
bitwise operators (+ - * / _ & | ~ = >) work on numbers of any size; '/' truncates towards zero
like C. True is -1 (all bits set), false is 0, and '?' / '#' test for non-zero.

    123 'c        push a number / a character code        a-z    push a variable reference
    $ % \\ @ ø    dup, drop, swap, rot (a b c -- b c a), pick (n ø copies the n-th item, 0 = top)
    :  ;          store (value ref --), fetch (ref -- value)
    [..] ! ? #    push a lambda, call it, cond[then]?, [cond][body]# (while)
    ^ , . "..." ß  read a char (-1 at EOF), write a char, write a decimal number, write a
                  string, flush.   {...} is a comment.
'O' and 'B' are accepted as ASCII spellings of 'ø' and 'ß' (as in several portable versions).
The 68000 inline-assembly command '`' is not supported. Calls and loops run on an explicit
stack, so recursion is only limited by memory.  -t traces every command to stderr.
"""
import sys


class FalseError(Exception):
    pass


class Lambda:
    __slots__ = ('start', 'end')

    def __init__(self, start, end):
        self.start, self.end = start, end

    def __repr__(self):
        return f'[λ{self.start}..{self.end}]'


def compile_false(src):
    """Turn the source into a token list; a lambda token holds the token range of its body."""
    toks = []          # (op, arg)
    opens = []
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if c.isdigit():
            j = i
            while j < n and src[j].isdigit():
                j += 1
            toks.append(('n', int(src[i:j])))
            i = j
            continue
        if c == "'":
            if i + 1 >= n:
                raise FalseError("' at end of program")
            toks.append(('n', ord(src[i + 1])))
            i += 2
            continue
        if c == '"':
            j = src.find('"', i + 1)
            if j < 0:
                raise FalseError('unterminated string')
            toks.append(('"', src[i + 1:j]))
            i = j + 1
            continue
        if c == '{':
            j = src.find('}', i + 1)
            if j < 0:
                raise FalseError('unterminated comment')
            i = j + 1
            continue
        if c == '[':
            opens.append(len(toks))
            toks.append(['[', None])
        elif c == ']':
            if not opens:
                raise FalseError(f'unmatched ] at offset {i}')
            k = opens.pop()
            toks[k][1] = len(toks) + 1      # body is toks[k+1 : len(toks)], resume after ']'
            toks.append((']', None))
        elif 'a' <= c <= 'z':
            toks.append(('v', ord(c) - 97))
        elif c in 'øO':
            toks.append(('ø', None))
        elif c in 'ßB':
            toks.append(('ß', None))
        elif c in '$%\\@:;!?#+-*/_&|~=>^,.':
            toks.append((c, None))
        elif c == '`':
            raise FalseError('` (68000 inline assembly) is not supported')
        elif c.isspace():
            pass
        else:
            raise FalseError(f'unknown command {c!r} at offset {i}')
        i += 1
    if opens:
        raise FalseError('unmatched [')
    return [tuple(t) for t in toks]


def run(src, inp=None, out=None, trace=False):
    inp = inp or sys.stdin.buffer
    out = out or sys.stdout
    toks = compile_false(src)
    st = []
    var = [0] * 26
    # frames: [pc, end] for code; ['#', cond, body, phase] for a while loop
    frames = [[0, len(toks)]]

    def pop():
        if not st:
            raise FalseError('stack underflow')
        return st.pop()

    def num(x):
        if not isinstance(x, int):
            raise FalseError(f'number expected, got {x!r}')
        return x

    def lam(x):
        if not isinstance(x, Lambda):
            raise FalseError(f'lambda expected, got {x!r}')
        return x

    while frames:
        f = frames[-1]
        if f[0] == '#':
            if f[3] == 0:
                f[3] = 1
                frames.append([f[1].start, f[1].end])
            else:
                if num(pop()):
                    f[3] = 0
                    frames.append([f[2].start, f[2].end])
                else:
                    frames.pop()
            continue
        pc = f[0]
        if pc >= f[1]:
            frames.pop()
            continue
        op, arg = toks[pc]
        f[0] = pc + 1
        if trace:
            print(f'{pc:5} {op}{"" if arg is None else arg}  {st[-6:]}', file=sys.stderr)
        if op == 'n':
            st.append(arg)
        elif op == 'v':
            st.append(('ref', arg))
        elif op == '[':
            st.append(Lambda(pc + 1, arg - 1))
            f[0] = arg
        elif op == '$':
            x = pop(); st.append(x); st.append(x)
        elif op == '%':
            pop()
        elif op == '\\':
            b = pop(); a = pop(); st.append(b); st.append(a)
        elif op == '@':
            c = pop(); b = pop(); a = pop(); st.append(b); st.append(c); st.append(a)
        elif op == 'ø':
            k = num(pop())
            if k < 0 or k >= len(st):
                raise FalseError(f'pick {k} out of range (stack depth {len(st)})')
            st.append(st[-1 - k])
        elif op == ':':
            r = pop(); v = pop()
            if not (isinstance(r, tuple) and r[0] == 'ref'):
                raise FalseError(f'variable reference expected, got {r!r}')
            var[r[1]] = v
        elif op == ';':
            r = pop()
            if not (isinstance(r, tuple) and r[0] == 'ref'):
                raise FalseError(f'variable reference expected, got {r!r}')
            st.append(var[r[1]])
        elif op == '!':
            l = lam(pop())
            frames.append([l.start, l.end])
        elif op == '?':
            l = lam(pop()); c = num(pop())
            if c:
                frames.append([l.start, l.end])
        elif op == '#':
            body = lam(pop()); cond = lam(pop())
            frames.append(['#', cond, body, 0])
        elif op in '+-*/&|=>':
            b = num(pop()); a = num(pop())
            if op == '+': st.append(a + b)
            elif op == '-': st.append(a - b)
            elif op == '*': st.append(a * b)
            elif op == '/':
                if b == 0:
                    raise FalseError('division by zero')
                q = abs(a) // abs(b)
                st.append(q if (a < 0) == (b < 0) else -q)
            elif op == '&': st.append(a & b)
            elif op == '|': st.append(a | b)
            elif op == '=': st.append(-1 if a == b else 0)
            elif op == '>': st.append(-1 if a > b else 0)
        elif op == '_':
            st.append(-num(pop()))
        elif op == '~':
            st.append(~num(pop()))
        elif op == '^':
            ch = inp.read(1)
            st.append(ch[0] if ch else -1)
        elif op == ',':
            out.write(chr(num(pop()) & 0x10FFFF))
        elif op == '.':
            out.write(str(num(pop())))
        elif op == '"':
            out.write(arg)
        elif op == 'ß':
            out.flush()
        else:
            raise FalseError(f'internal: bad token {op!r}')
    out.flush()
    return st


def main():
    args = sys.argv[1:]
    trace = '-t' in args
    args = [a for a in args if a != '-t']
    if len(args) != 1:
        sys.exit('usage: false.py [-t] program.f < input')
    sys.set_int_max_str_digits(0) if hasattr(sys, 'set_int_max_str_digits') else None
    with open(args[0], encoding='utf-8') as fh:
        src = fh.read()
    try:
        run(src, trace=trace)
    except FalseError as e:
        sys.stdout.flush()
        sys.exit(f'false.py: {e}')


if __name__ == '__main__':
    main()
