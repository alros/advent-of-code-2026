#!/usr/bin/env python3
"""Reference for Dec 10 part 1: per region, the fewest single-step instructions that bring every
robot onto a shelter; the answer is the product over the regions.

Robots are interchangeable, so the minimum is a min-cost assignment of robots to shelters with
shortest-path (BFS) distances; moving robots one at a time, a blocked robot can always "hand
over" its route to the one in its way, so collisions never add instructions.
  --analyze      per region: components, cycles, robots/shelters, assignment cost
  --exhaustive   also check each region with a collision-aware search of all robot placements
                 (small regions only)
"""
import sys
from collections import deque
from heapq import heappush, heappop


def regions(text):
    rows = [r.rstrip('\r') for r in text.split('\n')]
    out, cur = [], []
    for r in rows:
        if r.strip() == '':
            if cur:
                out.append(cur)
            cur = []
        else:
            cur.append(r)
    if cur:
        out.append(cur)
    return out


def cells(grid):
    return {(y, x): c for y, row in enumerate(grid) for x, c in enumerate(row) if c in '.@S'}


def nbrs(open_, p):
    y, x = p
    for q in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
        if q in open_:
            yield q


def bfs(open_, src):
    d = {src: 0}
    q = deque([src])
    while q:
        p = q.popleft()
        for n in nbrs(open_, p):
            if n not in d:
                d[n] = d[p] + 1
                q.append(n)
    return d


def min_cost_assignment(cost):
    """Min-cost flow (successive shortest paths) for a robots x shelters matrix, robots <= shelters."""
    R, S = len(cost), len(cost[0]) if cost else 0
    INF = float('inf')
    # nodes: 0 src, 1..R robots, R+1..R+S shelters, R+S+1 sink
    N = R + S + 2
    g = [[] for _ in range(N)]

    def add(u, v, cap, w):
        g[u].append([v, cap, w, len(g[v])])
        g[v].append([u, 0, -w, len(g[u]) - 1])
    for i in range(R):
        add(0, 1 + i, 1, 0)
        for j in range(S):
            if cost[i][j] < INF:
                add(1 + i, 1 + R + j, 1, cost[i][j])
    for j in range(S):
        add(1 + R + j, N - 1, 1, 0)
    total = flow = 0
    while flow < R:
        dist = [INF] * N
        dist[0] = 0
        prev = [None] * N
        inq = [False] * N
        q = deque([0])
        while q:  # Bellman-Ford/SPFA (negative residual edges)
            u = q.popleft()
            inq[u] = False
            for k, (v, cap, w, _) in enumerate(g[u]):
                if cap and dist[u] + w < dist[v]:
                    dist[v] = dist[u] + w
                    prev[v] = (u, k)
                    if not inq[v]:
                        inq[v] = True
                        q.append(v)
        if dist[N - 1] == INF:
            return None
        v = N - 1
        while v:
            u, k = prev[v]
            g[u][k][1] -= 1
            g[v][g[u][k][3]][1] += 1
            v = u
        total += dist[N - 1]
        flow += 1
    return total


def solve_region(grid):
    open_ = cells(grid)
    robots = [p for p, c in open_.items() if c == '@']
    shelters = [p for p, c in open_.items() if c == 'S']
    dists = [bfs(open_, r) for r in robots]
    cost = [[d.get(s, float('inf')) for s in shelters] for d in dists]
    return min_cost_assignment(cost)


def exhaustive(grid):
    """Dijkstra (unit steps = BFS) over sets of robot positions, collisions forbidden."""
    open_ = cells(grid)
    start = frozenset(p for p, c in open_.items() if c == '@')
    goal = {p for p, c in open_.items() if c == 'S'}
    seen = {start}
    q = deque([(start, 0)])
    while q:
        st, d = q.popleft()
        if st <= goal:
            return d
        for p in st:
            for n in nbrs(open_, p):
                if n not in st:
                    ns = st - {p} | {n}
                    if ns not in seen:
                        seen.add(ns)
                        q.append((ns, d + 1))
    return None


def analyze(grid):
    open_ = cells(grid)
    comp = {}
    out = []
    for p in open_:
        if p in comp:
            continue
        cid = len(out)
        d = bfs(open_, p)
        for c in d:
            comp[c] = cid
        n = len(d)
        e = sum(1 for c in d for m in nbrs(open_, c)) // 2
        r = sum(open_[c] == '@' for c in d)
        s = sum(open_[c] == 'S' for c in d)
        out.append((n, e - n + 1, r, s))
    return out


def main():
    args = sys.argv[1:]
    text = sys.stdin.read()
    prod = 1
    for i, grid in enumerate(regions(text)):
        v = solve_region(grid)
        if '--analyze' in args:
            comps = analyze(grid)
            print(f'region {i}: {len(grid)}x{max(map(len, grid))} cost={v} '
                  f'components(cells,cycles,robots,shelters)={comps}', file=sys.stderr)
        if '--exhaustive' in args:
            ex = exhaustive(grid)
            print(f'region {i}: exhaustive={ex} assignment={v}', file=sys.stderr)
            assert ex == v
        prod *= v
    print(prod)


if __name__ == '__main__':
    main()
