#!/usr/bin/env python3
"""Reference for part 2: rebuild the grid row by row, then solve the affine map
grid -> coordinates from nodes 1, 2, 3 with exact fractions.
Usage: reference-part2.py X1,Y1 X2,Y2 X3,Y3 TARGET < input.txt"""
import sys
from collections import defaultdict
from fractions import Fraction

adj = defaultdict(set)
for line in sys.stdin.read().split():
    src, rest = line.split("-")
    for dst in rest.split(","):
        adj[int(src)].add(int(dst))
        adj[int(dst)].add(int(src))

# first row: walk along the border from a corner to the next corner
corner = next(a for a in adj if len(adj[a]) == 2)
row = [corner, min(adj[corner])]
while len(adj[row[-1]]) == 3:
    row.append(next(b for b in adj[row[-1]] if b != row[-2] and len(adj[b]) < 4))
grid = [row]
placed = set(row)
while len(placed) < len(adj):
    nxt = [next(b for b in adj[a] if b not in placed) for a in grid[-1]]
    placed.update(nxt)
    grid.append(nxt)
pos = {a: (r, c) for r, line in enumerate(grid) for c, a in enumerate(line)}

pts = [tuple(map(int, s.split(","))) for s in sys.argv[1:4]]
target = int(sys.argv[4])
(r1, c1), (r2, c2), (r3, c3) = pos[1], pos[2], pos[3]
det = Fraction((r2 - r1) * (c3 - c1) - (r3 - r1) * (c2 - c1))
rt, ct = pos[target]
res = []
for k in range(2):
    d2, d3 = pts[1][k] - pts[0][k], pts[2][k] - pts[0][k]
    a = (d2 * (c3 - c1) - d3 * (c2 - c1)) / det      # per row
    b = ((r2 - r1) * d3 - (r3 - r1) * d2) / det      # per column
    res.append(pts[0][k] + a * (rt - r1) + b * (ct - c1))
print(",".join(str(x) for x in res))
