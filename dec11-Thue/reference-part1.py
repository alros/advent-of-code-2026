#!/usr/bin/env python3
"""Python reference: first line = starting acc, then `acc = acc + X` / `acc = X - acc`,
optionally followed by `if acc < Y` / `if acc > Y`; stops at an empty line or end of input."""
import re
import sys

LINE = re.compile(r'acc=(?:acc\+(-?\d+)|(-?\d+)-acc)(?:ifacc([<>])(-?\d+))?')
lines = sys.stdin.read().splitlines()
acc = int(lines[0].replace(' ', ''))
for raw in lines[1:]:
    text = raw.replace(' ', '')
    if not text:
        break
    m = LINE.fullmatch(text)
    if not m:
        sys.exit(f'bad line: {raw!r}')
    add, sub, rel, y = m.groups()
    if rel and not (acc < int(y) if rel == '<' else acc > int(y)):
        continue
    acc = acc + int(add) if add is not None else int(sub) - acc
print(acc)
