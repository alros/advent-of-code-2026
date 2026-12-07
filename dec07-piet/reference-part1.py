#!/usr/bin/env python3
"""Reference (plain Python): resolve SHOVEL recursively with memoisation."""
import sys

rules = {}
for line in sys.stdin.read().splitlines():
    w = line.split()
    if not w:
        continue
    if w[2] == "at":
        rules[w[0]] = ("at", tuple(map(int, w[3].split(","))))
    elif w[2] == "between":
        rules[w[0]] = ("between", w[3], w[5])
    else:
        rules[w[0]] = ("offset", tuple(map(int, w[2].split(","))), w[4])

memo = {}


def pos(name):
    if name not in memo:
        r = rules[name]
        if r[0] == "at":
            memo[name] = r[1]
        elif r[0] == "offset":
            (dx, dy), (x, y) = r[1], pos(r[2])
            memo[name] = (x + dx, y + dy)
        else:
            (ax, ay), (bx, by) = pos(r[1]), pos(r[2])
            assert (ax + bx) % 2 == 0 and (ay + by) % 2 == 0, "not exactly halfway"
            memo[name] = ((ax + bx) // 2, (ay + by) // 2)
    return memo[name]


sys.setrecursionlimit(100000)
print("%d,%d" % pos("SHOVEL"))
