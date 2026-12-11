#!/usr/bin/env python3
"""Random inputs for part 2: gen-part2.py SEED LINES MAXDIGITS [crlf|nonl|spaces|far]
A random start is run forward through a random program whose conditions mostly sit near the
running value (so lines branch, as in the example); its final value is the target, so at least
one start works.  `far`: the target is moved by one, often leaving no solution."""
import random
import sys

seed, n, digits = map(int, sys.argv[1:4])
opt = sys.argv[4] if len(sys.argv) > 4 else ''
rnd = random.Random(seed)
hi = 10 ** digits - 1


def num():
    v = rnd.randint(0, hi)
    return -v if rnd.random() < 0.3 else v


acc = start = num()
out = []
for _ in range(n):
    x = num()
    sub = rnd.random() < 0.5
    s = f'acc = {x} - acc' if sub else f'acc = acc + {x}'
    c = rnd.random()
    rel = None
    if c < 0.8:
        y = acc + rnd.randint(-3, 3) if rnd.random() < 0.7 else num()
        rel = '<' if rnd.random() < 0.5 else '>'
        s += f' if acc {rel} {y}'
    if rel is None or (acc < y if rel == '<' else acc > y):
        acc = x - acc if sub else acc + x
    if opt == 'spaces':
        s = ' ' + s.replace(' ', '  ') + ' '
    out.append(s)
target = acc + (1 if opt == 'far' else 0)
text = '\n'.join([str(target)] + out) + ('' if opt == 'nonl' else '\n')
sys.stdout.buffer.write(text.replace('\n', '\r\n').encode() if opt == 'crlf' else text.encode())
