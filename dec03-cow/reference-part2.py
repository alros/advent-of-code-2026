#!/usr/bin/env python3
"""Plain Python solution of part 2 (rotated squares too), only used to check the COW program.

A square fits in a box of size s = a + b (a >= 1, b >= 0) with one corner on each side:
top (0, b), right (b, s), bottom (s, a), left (a, 0) as (row, col) from the box corner.
"""
import sys

rows = [l for l in sys.stdin.read().split('\n') if l]
pts = {(r, c) for r, l in enumerate(rows) for c, ch in enumerate(l) if ch == '#'}
n = max([len(rows)] + [len(l) for l in rows])
print(sum(1 for r, c in pts for a in range(1, n) for b in range(n - a)
          if {(r + b, c + a), (r + a + b, c + a - b), (r + a, c - b)} <= pts))
