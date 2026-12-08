#!/usr/bin/env python3
"""Python reference for part 1: reference-part1.py < input.txt"""
import re
import sys

text = sys.stdin.read()
seed = re.search(r"Seed:\s*(\S+)", text).group(1)
start = int(re.search(r"Password start:\s*(\d+)", text).group(1))
length = int(re.search(r"Password length:\s*(\d+)", text).group(1))
s, n = seed, 1
while len(s) < start - 1 + length:
    s += s[n - 1:2 * n - 1][::-1]
    n += 1
print(s[start - 1:start - 1 + length])
