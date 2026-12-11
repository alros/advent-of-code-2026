#!/usr/bin/env python3
"""Python reference for part 2: first line = target, then the instructions.  Prints how many
starting values end at the target, found backwards (each line: the value itself if the line was
skipped, t - X / X - t if it ran).  --list also prints them; --brute LO HI instead counts by
running part 1 on every start in [LO, HI] (a check of the backwards search)."""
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
