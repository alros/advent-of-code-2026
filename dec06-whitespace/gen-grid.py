#!/usr/bin/env python3
"""Generate a random N x N grid puzzle (N odd) with shuffled, sparse ids.
Usage: gen-grid.py N SEED   -> input on stdout"""
import random
import sys

n, seed = int(sys.argv[1]), int(sys.argv[2])
rng = random.Random(seed)
ids = rng.sample(range(1, max(100, 40 * n * n)), n * n)
grid = [[ids[r * n + c] for c in range(n)] for r in range(n)]
lines = {}
for r in range(n):
    for c in range(n):
        for dr, dc in ((0, 1), (1, 0)):
            if r + dr < n and c + dc < n:
                a, b = grid[r][c], grid[r + dr][c + dc]
                if rng.random() < 0.5:
                    a, b = b, a
                lines.setdefault(a, []).append(b)
out = []
for a, bs in lines.items():
    rng.shuffle(bs)
    out.append(f"{a}-{','.join(map(str, bs))}")
rng.shuffle(out)
print("\n".join(out))
