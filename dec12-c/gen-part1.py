#!/usr/bin/env python3
"""Random inputs for part 1.  usage: gen-part1.py SEED [LETTERS [N [M [WALL%|maze]]]]

N is the side of the first maps (letters), M the side of the second maps (walls).  Unlike the
example, the second maps are fully random: openings anywhere on the border, corners included.
With `maze` (M odd) they are like the real input instead: random perfect mazes (trees) with one
opening in the middle of each side."""
import random
import sys

a = sys.argv[1:] + [None] * 5
rng = random.Random(int(a[0]))
nl = int(a[1] or rng.randint(1, 5))
n = int(a[2] or rng.randint(2, 4))
m = int(a[3] or rng.randint(2, 5))
maze = a[4] == 'maze'
wall = 0 if maze else int(a[4] or rng.randint(20, 55))


def gen_maze():
    g = [['#'] * m for _ in range(m)]
    h = (m - 1) // 2
    seen, stack = {(0, 0)}, [(0, 0)]
    g[1][1] = '.'
    while stack:
        y, x = stack[-1]
        nb = [(y + dy, x + dx) for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0))
              if 0 <= y + dy < h and 0 <= x + dx < h and (y + dy, x + dx) not in seen]
        if not nb:
            stack.pop()
            continue
        ny, nx = rng.choice(nb)
        seen.add((ny, nx))
        g[2 * ny + 1][2 * nx + 1] = '.'
        g[y + ny + 1][x + nx + 1] = '.'
        stack.append((ny, nx))
    c = m // 2
    g[0][c] = g[m - 1][c] = g[c][0] = g[c][m - 1] = '.'
    return [''.join(r) for r in g]


letters = rng.sample('aAbBcCdDxX0123456789zZTt', nl)
out = []
for c in letters:
    out.append(f'Room "{c}":\n')
    out += [''.join(rng.choice(letters) for _ in range(n)) for _ in range(n)]
    out.append('')
    if maze:
        out += gen_maze()
    else:
        out += [''.join('#' if rng.randrange(100) < wall else '.' for _ in range(m)) for _ in range(m)]
    out.append('\n')
print('\n'.join(out))
