#!/usr/bin/env python3
"""Random part-2 case with known answer.
Usage: gen-grid-part2.py N SEED OUTFILE
Writes the grid to OUTFILE and prints "X1,Y1 X2,Y2 X3,Y3 T EXPECTED" on stdout.
Coordinates are origin + r*u + c*v with random non-parallel integer vectors
u, v (any rotation, flip, shear and spacing)."""
import random
import sys

n, seed, outfile = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
rng = random.Random(seed)
cells = [(r, c) for r in range(n) for c in range(n)]
while True:
    special = rng.sample(cells, 3)
    (r1, c1), (r2, c2), (r3, c3) = special
    if (r2 - r1) * (c3 - c1) - (r3 - r1) * (c2 - c1) != 0:
        break
others = rng.sample(range(4, max(100, 40 * n * n)), n * n - 3)
grid = {}
for i, cell in enumerate(special):
    grid[cell] = i + 1
for cell in cells:
    if cell not in grid:
        grid[cell] = others.pop()

while True:
    u = (rng.randint(-9, 9), rng.randint(-9, 9))
    v = (rng.randint(-9, 9), rng.randint(-9, 9))
    if u[0] * v[1] - u[1] * v[0] != 0:
        break
ox, oy = rng.randint(-50, 100), rng.randint(-50, 100)


def coord(cell):
    r, c = cell
    return f"{ox + r * u[0] + c * v[0]},{oy + r * u[1] + c * v[1]}"


lines = {}
for (r, c), a in grid.items():
    for dr, dc in ((0, 1), (1, 0)):
        if (r + dr, c + dc) in grid:
            x, y = a, grid[(r + dr, c + dc)]
            if rng.random() < 0.5:
                x, y = y, x
            lines.setdefault(x, []).append(y)
out = []
for a, bs in lines.items():
    rng.shuffle(bs)
    out.append(f"{a}-{','.join(map(str, bs))}")
rng.shuffle(out)
with open(outfile, "w") as f:
    f.write("\n".join(out) + "\n")

target = rng.choice(cells)
print(coord(special[0]), coord(special[1]), coord(special[2]), grid[target], coord(target))
