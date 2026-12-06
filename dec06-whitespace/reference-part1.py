#!/usr/bin/env python3
"""Reference: the middle node is the graph center (minimum BFS eccentricity)."""
import sys
from collections import defaultdict, deque

adj = defaultdict(set)
for line in sys.stdin.read().split():
    src, rest = line.split("-")
    for dst in rest.split(","):
        adj[int(src)].add(int(dst))
        adj[int(dst)].add(int(src))


def ecc(s):
    dist = {s: 0}
    q = deque([s])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return max(dist.values())


print(min(adj, key=ecc))
