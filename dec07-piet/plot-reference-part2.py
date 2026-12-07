#!/usr/bin/env python3
"""Reference for plot-part2.png: a 1:1 text map of every node that can be located.

A name can be defined by several lines (all of them are rules for the same node).
Nodes are located from "at" lines (the first one wins), then rules are applied in both directions until
nothing changes:  B = A + d  /  A = B - d,  C = (A+B)/2  /  B = 2C - A  /  A = 2C - B.
(halves are floored).  Output:
    line 1  : origin MINX,MINY
    matrix  : x left to right, y top to bottom; the cell holds the first letter of
              the node id (on overlaps: of the node defined first); trailing spaces
              are not printed
    then    : one WARNING line per cell holding more than one label, sorted by
              position, labels in definition order, with absolute and matrix
              (col,row from the origin) coordinates
    last    : placed P of N nodes
"""
import sys

rules, names = [], []


def node(n):
    if n not in index:
        index[n] = len(names)
        names.append(n)
    return index[n]


index = {}
for line in sys.stdin.read().splitlines():
    w = line.split()
    if not w:
        continue
    node(w[0])
    if w[2] == "at":
        rules.append((w[0], "at", tuple(map(int, w[3].split(",")))))
    elif w[2] == "between":
        rules.append((w[0], "mid", w[3], w[5]))
    else:
        rules.append((w[0], "off", tuple(map(int, w[2].split(","))), w[4]))
for r in rules:  # undefined names get numbers after all defined ones, in order of first use
    for x in r[2:]:
        if isinstance(x, str):
            node(x)

pos = {}
for r in rules:  # a name can be defined by several lines: the first "at" wins
    if r[1] == "at" and r[0] not in pos:
        pos[r[0]] = r[2]
changed = True
while changed:
    changed = False
    for r in rules:
        if r[1] == "off":
            b, _, (dx, dy), a = r
            if a in pos and b not in pos:
                pos[b] = (pos[a][0] + dx, pos[a][1] + dy)
                changed = True
            elif b in pos and a not in pos:
                pos[a] = (pos[b][0] - dx, pos[b][1] - dy)
                changed = True
        elif r[1] == "mid":
            c, _, a, b = r
            if c not in pos and a in pos and b in pos:
                pos[c] = ((pos[a][0] + pos[b][0]) // 2, (pos[a][1] + pos[b][1]) // 2)
                changed = True
            elif c in pos and a in pos and b not in pos:
                pos[b] = (2 * pos[c][0] - pos[a][0], 2 * pos[c][1] - pos[a][1])
                changed = True
            elif c in pos and b in pos and a not in pos:
                pos[a] = (2 * pos[c][0] - pos[b][0], 2 * pos[c][1] - pos[b][1])
                changed = True

placed = sorted(pos, key=lambda n: (pos[n][1], pos[n][0], index[n]))
out = []
if placed:
    x0 = min(p[0] for p in pos.values())
    y0 = min(p[1] for p in pos.values())
    out.append("origin %d,%d" % (x0, y0))
    row, col, last = 0, 0, None
    for n in placed:
        x, y = pos[n][0] - x0, pos[n][1] - y0
        if (x, y) == last:
            continue
        if y > row:
            out.append("\n" * (y - row))
            row, col = y, 0
        out.append(" " * (x - col) + n[0])
        col, last = x + 1, (x, y)
    out.append("\n")
    cells = {}
    for n in placed:
        cells.setdefault(pos[n], []).append(n)
    for p in sorted(cells, key=lambda p: (p[1], p[0])):
        if len(cells[p]) > 1:
            out.append("WARNING: overlapping labels at %d,%d (col %d, row %d): %s\n"
                       % (p[0], p[1], p[0] - x0, p[1] - y0, " ".join(cells[p])))
else:
    out.append("origin -\n")
out.append("placed %d of %d nodes\n" % (len(pos), len(names)))
# the matrix starts on the line after the header
sys.stdout.write(out[0] + "\n" + "".join(out[1:]) if placed else "".join(out))
