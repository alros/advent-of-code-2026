#!/usr/bin/env python3
"""Random puzzle: gen-part1.py MAXSTART SEED [crlf|nonl]

A seed of 2-12 lowercase letters, a start in 1..MAXSTART (sometimes inside the
seed itself, so no loop is needed) and a length of 1-20."""
import random
import string
import sys

maxstart, seed = int(sys.argv[1]), int(sys.argv[2])
style = sys.argv[3] if len(sys.argv) > 3 else ""
rnd = random.Random(seed)
word = "".join(rnd.choice(string.ascii_lowercase) for _ in range(rnd.randint(2, 12)))
if rnd.random() < 0.15:
    start = rnd.randint(1, len(word))
    length = rnd.randint(1, len(word) - start + 1)
else:
    start, length = rnd.randint(1, maxstart), rnd.randint(1, 20)
nl = "\r\n" if style == "crlf" else "\n"
text = nl.join([f"Seed: {word}", f"Password start: {start}", f"Password length: {length}"])
sys.stdout.write(text + ("" if style == "nonl" else nl))
