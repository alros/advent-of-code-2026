#!/usr/bin/env python3
"""Middle-port reference for solution-part1.chef, independent of its sweeps: every block is
summarised by the distances between the middle cells of its four sides, computed with Dijkstra
on the graph of the 4 middle ports of every block of the grid below.  Valid when every block
opens only at the middles of its sides (the real input, the example, gen-part1.py).

usage: reference-part1.py [input-file] [-k K]     (K >= 1, default 9)"""
import heapq
import re
import sys

INF = float('inf')


def parse(text):
    rooms, order, cur, maps = {}, [], None, []
    for line in text.replace('\r', '').split('\n') + ['']:
        m = re.match(r'Room "(.)":', line)
        if m:
            cur = m[1]
            order.append(cur)
            rooms[cur] = [[], []]
            maps = 0
            started = False
        elif line.strip():
            rooms[cur][maps].append(line.strip())
            started = True
        elif cur and started:
            maps, started = 1, False
    return rooms, order


def compose(grid, D):
    """D[c][(p, q)]: distance between sides p, q (0 N, 1 E, 2 S, 3 W) of a block of type c"""
    n = len(grid)
    h = n // 2
    big = {0: (0, h, 0), 1: (h, n - 1, 1), 2: (n - 1, h, 2), 3: (h, 0, 3)}
    step = {0: (-1, 0, 2), 1: (0, 1, 3), 2: (1, 0, 0), 3: (0, -1, 1)}
    res = {}
    for s in range(4):
        dist = {big[s]: 0}
        pq = [(0, big[s])]
        while pq:
            d, (i, j, p) = heapq.heappop(pq)
            if d > dist.get((i, j, p), INF):
                continue
            nxt = [((i, j, q), D[grid[i][j]][(p, q)]) for q in range(4) if q != p]
            di, dj, q = step[p]
            if 0 <= i + di < n and 0 <= j + dj < n:
                nxt.append(((i + di, j + dj, q), 1))
            for v, w in nxt:
                if d + w < dist.get(v, INF):
                    dist[v] = d + w
                    heapq.heappush(pq, (d + w, v))
        for t in range(4):
            res[(s, t)] = dist.get(big[t], INF)
    return res


def solve(text, K=9):
    rooms, order = parse(text)
    cells = {'.': {(p, q): 0 for p in range(4) for q in range(4)},
             '#': {(p, q): INF for p in range(4) for q in range(4)}}
    D = {c: compose(rooms[c][1], cells) for c in order}
    for _ in range(K - 1):
        D = {c: compose(rooms[c][0], D) for c in order}
    start = 'T' if 'T' in rooms else order[0]
    return compose(rooms[start][0], D)[(3, 1)]


if __name__ == '__main__':
    args = sys.argv[1:]
    K = 9
    if '-k' in args:
        i = args.index('-k')
        K = int(args[i + 1])
        del args[i:i + 2]
    text = open(args[0]).read() if args else sys.stdin.read()
    print(solve(text, K))
