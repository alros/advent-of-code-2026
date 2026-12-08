#!/usr/bin/env python3
"""Python reference for part 2: reference-part2.py < input.txt

Walks each password position back to the seed instead of building the text.
`reference-part2.py --check` compares that walk with the brute-force text."""
import math
import random
import re
import sys

OFFSET = 100000000000000


def letter(seed, p):
    """letter at 0-based position p of the text grown from seed"""
    while p >= len(seed):
        m = p - len(seed)                         # offset after the seed
        n = (1 + math.isqrt(8 * m + 1)) // 2      # loop n added offsets t .. t + n - 1
        t = n * (n - 1) // 2
        p = 2 * n - 2 - (m - t)                   # reversed copy of positions n-1 .. 2n-2
    return seed[p]


def password(seed, start, length):
    return "".join(letter(seed, start - 1 + i) for i in range(length))


if sys.argv[1:] == ["--check"]:
    rnd = random.Random(1)
    for _ in range(500):
        seed = "".join(rnd.choice("abcdefgh") for _ in range(rnd.randint(2, 12)))
        start, length = rnd.randint(1, 5000), rnd.randint(1, 20)
        s, n = seed, 1
        while len(s) < start - 1 + length:
            s += s[n - 1:2 * n - 1][::-1]
            n += 1
        assert password(seed, start, length) == s[start - 1:start - 1 + length], (seed, start, length)
    print("ok")
else:
    text = sys.stdin.read()
    seed = re.search(r"Seed:\s*(\S+)", text).group(1)
    start = int(re.search(r"Password start:\s*(\d+)", text).group(1))
    length = int(re.search(r"Password length:\s*(\d+)", text).group(1))
    print(password(seed, start + OFFSET, length))
