#!/usr/bin/env python3
"""Python reference for part 2: first line = target, then the instructions.  Prints how many
starting values end at the target.

Backwards over the lines, keeping the possible values as disjoint, non-adjacent ranges.  For a
line `acc = g(acc) if C` and a range R of values coming out of it, the values going in are
  A = R ∩ not-C                (the line was skipped)
  B = g⁻¹(R) ∩ C              (the line ran; g⁻¹(v) = v - X or X - v)
A lies on one side of the threshold and B on the other, so two ranges can only become adjacent
across the threshold: one merge per line at most, and the list never needs sorting.  Different
outputs have different inputs, so the answer is the total size of the ranges at the end.

--points   the same backwards search on single values (fine for the example, hopeless on inputs
           whose answer is huge); --list prints them
--brute LO HI   count by running every start in [LO, HI] forwards
--stats    print the number of ranges after each line
"""
import re
import sys

LINE = re.compile(r'acc=(?:acc\+(-?\d+)|(-?\d+)-acc)(?:ifacc([<>])(-?\d+))?')
lines = sys.stdin.read().splitlines()
target = int(lines[0].replace(' ', ''))
prog = []
for raw in lines[1:]:
    text = raw.replace(' ', '')
    if not text:
        break
    m = LINE.fullmatch(text)
    if not m:
        sys.exit(f'bad line: {raw!r}')
    add, sub, rel, y = m.groups()
    prog.append((None if add is None else int(add), None if sub is None else int(sub), rel,
                 None if y is None else int(y)))


def holds(rel, y, a):
    return rel is None or (a < y if rel == '<' else a > y)


if '--brute' in sys.argv:
    i = sys.argv.index('--brute')
    lo, hi = int(sys.argv[i + 1]), int(sys.argv[i + 2])
    count = 0
    for a in range(lo, hi + 1):
        acc = a
        for add, sub, rel, y in prog:
            if holds(rel, y, acc):
                acc = acc + add if add is not None else sub - acc
        count += acc == target
    print(count)
    sys.exit()

if '--points' in sys.argv:
    vals = [target]
    for add, sub, rel, y in reversed(prog):
        nxt = []
        for t in vals:
            if rel is not None and not holds(rel, y, t):
                nxt.append(t)
            b = t - add if add is not None else sub - t
            if holds(rel, y, b):
                nxt.append(b)
        vals = nxt
    assert len(vals) == len(set(vals))
    print(len(vals))
    if '--list' in sys.argv:
        print(', '.join(map(str, sorted(vals))))
    sys.exit()

INF = float('inf')
ranges = [(target, target)]
stats = []
for add, sub, rel, y in reversed(prog):
    if rel == '<':
        yes, no = (-INF, y - 1), (y, INF)
    elif rel == '>':
        yes, no = (y + 1, INF), (-INF, y)
    else:
        yes, no = (-INF, INF), None
    nxt, a_edge, b_edge = [], None, None
    for lo, hi in ranges:
        if no:                                  # A: skipped
            a, b = max(lo, no[0]), min(hi, no[1])
            if a <= b:
                nxt.append((a, b))
                if (rel == '<' and a == y) or (rel == '>' and b == y):
                    a_edge = len(nxt) - 1
        a, b = (lo - add, hi - add) if add is not None else (sub - hi, sub - lo)
        a, b = max(a, yes[0]), min(b, yes[1])   # B: ran
        if a <= b:
            nxt.append((a, b))
            if (rel == '<' and b == y - 1) or (rel == '>' and a == y + 1):
                b_edge = len(nxt) - 1
    if a_edge is not None and b_edge is not None:
        (a1, b1), (a2, b2) = nxt[a_edge], nxt[b_edge]
        nxt[a_edge] = (min(a1, a2), max(b1, b2))
        del nxt[b_edge]
    ranges = nxt
    stats.append(len(ranges))
s = sorted(ranges)
assert all(s[i][1] + 1 < s[i + 1][0] for i in range(len(s) - 1)), 'ranges overlap or touch'
print(sum(b - a + 1 for a, b in ranges))
if '--stats' in sys.argv:
    print(stats, file=sys.stderr)
