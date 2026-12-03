#!/usr/bin/env python3
"""Compare solution-part2.mb (run by tools/malbolge) with a Python reference.

Part 2: rearrange the robot program to maximise the distance.  The reference
uses the greedy order (all r, then v, b, g, y, o); for short programs it is
also checked against a brute force over all distinct permutations.
"""
import itertools
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WAY = "roygbv"
ORDER = "rvbgyo"


def distance(letters):
    cur, total = 0, 0
    for ch in letters:
        t = WAY.index(ch)
        total += (t - cur - 1) % 6 + 1
        cur = t
    return total


def reference(text):
    letters = [c for c in text if c in WAY]
    return distance(sorted(letters, key=ORDER.index))


def brute(text):
    letters = [c for c in text if c in WAY]
    return max([distance(p) for p in set(itertools.permutations(letters))] or [0])


def run(text):
    out = subprocess.run([os.path.join(ROOT, "tools", "malbolge"), os.path.join(ROOT, "solution-part2.mb")],
                         input=text.encode(), capture_output=True, check=True)
    return out.stdout.decode()


def main():
    rnd = random.Random(2026)
    for _ in range(300):
        t = "".join(rnd.choice(WAY) for _ in range(rnd.randint(0, 7)))
        assert brute(t) == reference(t), t
    cases = ["roygbv\n", "vbgyor\n", "vvvvvv\n", "", "\n", "r", "o", "rrrr\r\n", "roygbv\r\nvbgyor\r\n"]
    cases += [c for c in WAY] + [a + b for a in WAY for b in WAY]
    cases += ["".join(rnd.choice(WAY) for _ in range(rnd.randint(1, 60))) + rnd.choice(["", "\n"]) for _ in range(40)]
    cases += ["".join(rnd.choice(rnd.sample(WAY, rnd.randint(1, 5))) for _ in range(rnd.randint(1, 40))) for _ in range(40)]
    cases += ["\n".join("".join(rnd.choice(WAY) for _ in range(80)) for _ in range(250)) + "\n"]  # 20000 letters
    fails = 0
    for text in cases:
        want = "%d\n" % reference(text)
        got = run(text)
        if got != want:
            fails += 1
            print("FAIL %r: want %r got %r" % (text[:40], want, got))
    print("%d cases, %d failures" % (len(cases), fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
