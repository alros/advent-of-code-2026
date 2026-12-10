#!/usr/bin/env python3
"""Reference for Dec 10 part 2: one instruction sequence drives every robot of a region at once
(a robot facing a wall stays put); the minimum is the length of the shortest sequence after
which every robot stands on a shelter.  Product over the regions.

Plain BFS over the tuple of robot positions.  Robots that share a maze are rejected (the puzzle
does not say what a collision does), as is a region that can never be solved.
  --path   print each region's shortest sequence (U/D/L/R) and BFS size to stderr
"""
import sys
from collections import deque

sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
ref1 = __import__('reference-part1')

DIRS = (('U', -1, 0), ('D', 1, 0), ('L', 0, -1), ('R', 0, 1))


def solve_region(grid):
    open_ = ref1.cells(grid)
    robots = tuple(sorted(p for p, c in open_.items() if c == '@'))
    shelters = {p for p, c in open_.items() if c == 'S'}
    comp = {}
    for r in robots:
        for c in ref1.bfs(open_, r):
            if c in comp:
                raise SystemExit('error: robots share a maze')
            comp[c] = r
    prev = {robots: None}
    q = deque([robots])
    while q:
        st = q.popleft()
        if all(p in shelters for p in st):
            path = []
            while prev[st]:
                st, d = prev[st]
                path.append(d)
            return ''.join(reversed(path)), len(prev)
        for name, dy, dx in DIRS:
            ns = tuple((y + dy, x + dx) if (y + dy, x + dx) in open_ else (y, x) for y, x in st)
            if ns not in prev:
                prev[ns] = (st, name)
                q.append(ns)
    raise SystemExit('error: the robots can never all reach a shelter')


def main():
    prod = 1
    for grid in ref1.regions(sys.stdin.read()):
        path, n = solve_region(grid)
        if '--path' in sys.argv:
            print(f'{len(path)} {path} (states {n})', file=sys.stderr)
        prod *= len(path)
    print(prod)


if __name__ == '__main__':
    main()
