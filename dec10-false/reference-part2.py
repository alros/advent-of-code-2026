#!/usr/bin/env python3
"""Reference for Dec 10 part 2: one instruction sequence drives every robot of a region at once
(a robot facing a wall stays put); the minimum is the length of the shortest sequence after
which every robot stands on a shelter.  Product over the regions.

Default: breadth-first search over the tuple of robot positions, pruned by an admissible bound
h = the largest exact answer over the pairs of robots (computed by a backward BFS over each
pair's states); the budget B starts at h(start) and grows until a solution appears.
  --plain  plain BFS over the joint states (only for small regions)
  --path   print each region's shortest sequence (U/D/L/R) and the number of states touched
Robots that share a maze are rejected (the puzzle does not say what a collision does), as is a
region that can never be solved.
"""
import os
import sys
from collections import deque
from itertools import combinations

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ref1 = __import__('reference-part1')

DIRS = (('U', -1, 0), ('D', 1, 0), ('L', 0, -1), ('R', 0, 1))


def robots_tables(grid):
    """Per robot: (move table [dir][local tile] -> local tile, start, shelter set)."""
    open_ = ref1.cells(grid)
    robots = sorted(p for p, c in open_.items() if c == '@')
    shelters = {p for p, c in open_.items() if c == 'S'}
    seen = set()
    out = []
    for r in robots:
        comp = sorted(ref1.bfs(open_, r))
        if seen & set(comp):
            raise SystemExit('error: two robots share a maze')
        seen |= set(comp)
        idx = {p: i for i, p in enumerate(comp)}
        t = [[idx.get((y + dy, x + dx), idx[(y, x)]) for (y, x) in comp] for _, dy, dx in DIRS]
        out.append((t, idx[r], {idx[s] for s in shelters if s in idx}))
    return out


def pair_table(a, b):
    """Exact remaining steps for every (pa, pb), by backward BFS over the pair graph."""
    na, nb = len(a[0][0]), len(b[0][0])
    rev = [[] for _ in range(na * nb)]
    for pa in range(na):
        for pb in range(nb):
            for d in range(4):
                rev[a[0][d][pa] * nb + b[0][d][pb]].append(pa * nb + pb)
    dist = [-1] * (na * nb)
    q = deque(pa * nb + pb for pa in a[2] for pb in b[2])
    for s in q:
        dist[s] = 0
    while q:
        s = q.popleft()
        for p in rev[s]:
            if dist[p] < 0:
                dist[p] = dist[s] + 1
                q.append(p)
    return dist, nb


def search(tabs, plain=False):
    k = len(tabs)
    if plain or k < 2:
        h = lambda s: 0
        B = float('inf')
    else:
        pairs = [(i, j, *pair_table(tabs[i], tabs[j])) for i, j in combinations(range(k), 2)]
        INF = float('inf')
        h = lambda s: max((t[s[i] * nb + s[j]] if t[s[i] * nb + s[j]] >= 0 else INF)
                          for i, j, t, nb in pairs)
    start = tuple(t[1] for t in tabs)
    if not plain and k >= 2:
        B = h(start)
        if B == float('inf'):
            raise SystemExit('error: the robots can never all reach a shelter')
    total = 0
    while True:
        prev = {start: None}
        front = [start]
        d = 0
        cut = False                  # did the budget prune anything?
        while front:
            for s in front:
                if all(s[i] in tabs[i][2] for i in range(k)):
                    path = []
                    while prev[s]:
                        s, c = prev[s]
                        path.append(c)
                    return ''.join(reversed(path)), total + len(prev)
            nxt = []
            for s in front:
                for di, (name, _, _) in enumerate(DIRS):
                    ns = tuple(tabs[i][0][di][s[i]] for i in range(k))
                    if ns not in prev:
                        prev[ns] = (s, name)
                        if d + 1 + h(ns) <= B:
                            nxt.append(ns)
                        else:
                            cut = True
            front = nxt
            d += 1
        if B == float('inf') or not cut:
            raise SystemExit('error: the robots can never all reach a shelter')
        total += len(prev)
        B += 1


def main():
    plain = '--plain' in sys.argv
    prod = 1
    for grid in ref1.regions(sys.stdin.read()):
        path, n = search(robots_tables(grid), plain)
        if '--path' in sys.argv:
            print(f'{len(path)} {path} (states {n})', file=sys.stderr)
        prod *= len(path)
    print(prod)


if __name__ == '__main__':
    main()
