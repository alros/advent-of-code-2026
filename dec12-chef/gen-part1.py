#!/usr/bin/env python3
"""Random inputs that keep the recipe's assumption: every block opens only at the middle of each
side.  Room '#' is closed (all walls, its letter map is itself); every other room has its border
letters '#' but the middles, and its wall map has walls on the border but the middles, an open
middle cross (so a path always exists) and random walls elsewhere.

usage: gen-part1.py SEED [ROOMS [N [M [WALL%]]]]   (N, M odd: letter map and wall map sizes)"""
import random
import sys

a = sys.argv[1:] + [''] * 5
rng = random.Random(int(a[0]))
rooms = int(a[1]) if a[1] else rng.randint(1, 6)
n = int(a[2]) if a[2] else rng.choice([3, 5])
m = int(a[3]) if a[3] else rng.choice([3, 5, 7])
wall = int(a[4]) if a[4] else rng.randint(0, 60)
pool = list('ABCDEFGHIJKLMNOPQRSUVWXYZabcdefghijklmnopqrstuvwxyz0123456789')
rng.shuffle(pool)
letters = pool[:rooms]
if rng.random() < 0.7:
    letters[rng.randrange(rooms)] = 'T'
out = []
order = rng.sample(letters, rooms)
order.insert(rng.randint(1, rooms), '#')     # never first: it would be the start
for c in order:
    out.append(f'Room "{c}":')
    if c == '#':
        out += ['#' * n] * n + [''] + ['#' * m] * m + ['']
        continue
    hn, hm = n // 2, m // 2
    for i in range(n):
        out.append(''.join(rng.choice(letters) if 0 < i < n - 1 and 0 < j < n - 1 or hn in (i, j)
                           else '#' for j in range(n)))
    out.append('')
    for i in range(m):
        row = ''
        for j in range(m):
            border = i in (0, m - 1) or j in (0, m - 1)
            if hm in (i, j):
                row += '.'
            elif border:
                row += '#'
            else:
                row += '#' if rng.randrange(100) < wall else '.'
        out.append(row)
    out.append('')
print('\n'.join(out).rstrip('\n'))
