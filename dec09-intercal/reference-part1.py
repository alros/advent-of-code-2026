#!/usr/bin/env python3
"""Reference for day 9 part 1: resolve damaged traces, then sum the print times.

A damaged tile becomes a shape when exactly one of the six shapes is consistent with its four
sides. A side must connect if the neighbour is a trace connecting back, cannot connect if the
neighbour is off the board, an obstruction or a trace that does not connect back, and is unknown
if the neighbour is still damaged. Repeat until nothing changes.
Usage: reference-part1.py [--grid] < input
"""
import sys

# directions: up, right, down, left
CONN = {'|': (1, 0, 1, 0), '-': (0, 1, 0, 1), 'F': (0, 1, 1, 0),
        '7': (0, 0, 1, 1), 'L': (1, 1, 0, 0), 'J': (1, 0, 0, 1)}
COST = {'|': 2, '-': 3, 'F': 5, '7': 7, 'L': 11, 'J': 13}
DIRS = ((-1, 0), (0, 1), (1, 0), (0, -1))


def resolve(g):
    h, w = len(g), len(g[0]) if g else 0
    changed = True
    while changed:
        changed = False
        for r in range(h):
            for c in range(w):
                if g[r][c] != '.':
                    continue
                need = []
                for d, (dr, dc) in enumerate(DIRS):
                    rr, cc = r + dr, c + dc
                    if not (0 <= rr < h and 0 <= cc < w) or g[rr][cc] == '#':
                        need.append(0)
                    elif g[rr][cc] == '.':
                        need.append(None)
                    else:
                        need.append(CONN[g[rr][cc]][(d + 2) % 4])
                ok = [s for s, cn in CONN.items()
                      if all(n is None or n == x for n, x in zip(need, cn))]
                if len(ok) == 1:
                    g[r][c] = ok[0]
                    changed = True
    return g


def main():
    lines = [l.rstrip('\r\n') for l in sys.stdin.read().split('\n')]
    g = [list(l) for l in lines if l]
    resolve(g)
    if '--grid' in sys.argv:
        print('\n'.join(''.join(r) for r in g))
    print(sum(COST[ch] * (1 + r + 1000 * c)
              for r, row in enumerate(g) for c, ch in enumerate(row) if ch in COST))


main()
