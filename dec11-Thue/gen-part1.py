#!/usr/bin/env python3
"""Random inputs: gen-part1.py SEED LINES MAXDIGITS [crlf|nonl|spaces]"""
import random
import sys

seed, n, digits = map(int, sys.argv[1:4])
opt = sys.argv[4] if len(sys.argv) > 4 else ''
rnd = random.Random(seed)


def num():
    v = rnd.randint(0, 10 ** rnd.randint(1, digits) - 1)
    return -v if rnd.random() < 0.35 else v


out = [str(num())]
for _ in range(n):
    x = num()
    s = f'acc = acc + {x}' if rnd.random() < 0.5 else f'acc = {x} - acc'
    c = rnd.random()
    if c < 0.3:
        s += f' if acc < {num()}'
    elif c < 0.6:
        s += f' if acc > {num()}'
    if opt == 'spaces':
        s = s.replace(' ', '  ') + ' '
    out.append(s)
text = '\n'.join(out) + ('' if opt == 'nonl' else '\n')
sys.stdout.buffer.write(text.replace('\n', '\r\n').encode() if opt == 'crlf' else text.encode())
