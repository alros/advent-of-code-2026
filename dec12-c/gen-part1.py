#!/usr/bin/env python3
"""Random inputs for part 1.  usage: gen-part1.py SEED [LETTERS [N [M [WALL%]]]]

N is the side of the first maps (letters), M the side of the second maps (walls).  Unlike the
example, the second maps are fully random: openings anywhere on the border, corners included."""
import random
import sys

a = sys.argv[1:] + [None] * 5
rng = random.Random(int(a[0]))
nl = int(a[1] or rng.randint(1, 5))
n = int(a[2] or rng.randint(2, 4))
m = int(a[3] or rng.randint(2, 5))
wall = int(a[4] or rng.randint(20, 55))
letters = rng.sample('aAbBcCdDxX0123456789zZ', nl)
out = []
for c in letters:
    out.append(f'Room "{c}":\n')
    out += [''.join(rng.choice(letters) for _ in range(n)) for _ in range(n)]
    out.append('')
    out += [''.join('#' if rng.randrange(100) < wall else '.' for _ in range(m)) for _ in range(m)]
    out.append('\n')
print('\n'.join(out))
