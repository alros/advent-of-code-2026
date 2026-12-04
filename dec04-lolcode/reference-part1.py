#!/usr/bin/env python3
"""Brute-force reference for part 1: for each line, the shortest pattern
(found by enumerating every letter string) that, repeated, matches the code."""
import itertools
import sys


def fits(code, pattern):
    return all(c == "?" or c == pattern[i % len(pattern)] for i, c in enumerate(code))


def shortest(code):
    for n in range(1, len(code) + 1):
        if any(fits(code, p) for p in itertools.product("roygbv", repeat=n)):
            return n


print(sum(shortest(line.strip()) for line in sys.stdin if line.strip()))
