#!/usr/bin/env python3
"""Plain Python solution, only used to check the COW program."""
import sys

rows = [l for l in sys.stdin.read().split('\n') if l]
pts = {(r, c) for r, l in enumerate(rows) for c, ch in enumerate(l) if ch == '#'}
print(sum(1 for r, c in pts for k in range(1, len(rows))
          if {(r, c + k), (r + k, c), (r + k, c + k)} <= pts))
