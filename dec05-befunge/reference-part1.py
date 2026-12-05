#!/usr/bin/env python3
"""Brute-force reference: sum of distinct displays reachable with <= 3 buttons."""
import re, sys
from itertools import product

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
seen = set()
for n in range(4):
    for combo in product(buttons, repeat=n):
        d = 0
        for b in combo:
            d = press(d, b)
        seen.add(d)
print(sum(seen))
