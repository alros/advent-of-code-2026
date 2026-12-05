#!/usr/bin/env python3
"""Reference: sum of distinct displays (max 4 digits) reachable with any presses."""
import re, sys

def press(d, b):
    if b == "oct":  return int(oct(d)[2:])
    if b == "bksp": return d // 10
    if b[0] == "*": return d * int(b[1:])
    if b[0] == "/": return d // int(b[1:])
    if "->" in b:
        a, c = b.split("->")
        return int(str(d).replace(a, c))
    return int(b) if d == 0 else d * 10 + int(b)

buttons = re.findall(r"\[([^\]]*)\]", sys.stdin.read())
seen, todo = {0}, [0]
while todo:
    d = todo.pop()
    for b in buttons:
        e = press(d, b)
        if e <= 9999 and e not in seen:
            seen.add(e)
            todo.append(e)
print(sum(seen))
