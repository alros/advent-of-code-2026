#!/usr/bin/env python3
"""Brute-force reference for part 1: really expands the map and runs a BFS.

usage: reference-part1.py [file] [-k EXPANSIONS] [--print]
The initial map is room T (the first room if there is no T).
Only usable for small EXPANSIONS (the grid side is n**(k+1) * m)."""
import sys
from collections import deque


def parse(text):
    rooms, order, cur, blocks = {}, [], None, []
    for line in text.replace('\r', '').split('\n') + ['']:
        line = line.rstrip()
        if line.startswith('Room'):
            cur = line[line.index('"') + 1]
            order.append(cur)
            rooms[cur] = []
        elif line:
            if not blocks or blocks[-1] is None:
                blocks.append([])
                rooms[cur].append(blocks[-1])
            blocks[-1].append(line)
        else:
            if blocks and blocks[-1] is not None:
                blocks.append(None)
    return rooms, order


def expand(grid, maps):
    out = []
    for row in grid:
        for r in range(len(maps[row[0]])):
            out.append(''.join(maps[c][r] for c in row))
    return out


def solve(rooms, order, k, show=False):
    first = {c: v[0] for c, v in rooms.items()}
    second = {c: v[1] for c, v in rooms.items()}
    grid = ['T' if 'T' in rooms else order[0]]
    for _ in range(k):
        grid = expand(grid, first)
    grid = expand(grid, second)
    h, w = len(grid), len(grid[0])
    dist = [[-1] * w for _ in range(h)]
    q = deque()
    for y in range(h):
        if grid[y][0] == '.':
            dist[y][0] = 0
            q.append((y, 0))
    while q:
        y, x = q.popleft()
        if x == w - 1:
            return dist[y][x]
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and grid[ny][nx] == '.' and dist[ny][nx] < 0:
                dist[ny][nx] = dist[y][x] + 1
                q.append((ny, nx))
    return -1


if __name__ == '__main__':
    args = sys.argv[1:]
    k = 8
    if '-k' in args:
        i = args.index('-k')
        k = int(args[i + 1])
        del args[i:i + 2]
    text = open(args[0]).read() if args else sys.stdin.read()
    rooms, order = parse(text)
    print(solve(rooms, order, k))
