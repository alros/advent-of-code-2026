#!/usr/bin/env python3
"""Compare solution-part1.mb (run by tools/malbolge) with a Python reference."""
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WAY = "roygbv"


def reference(text):
    cur, total = 0, 0
    for ch in text:
        if ch in WAY:
            t = WAY.index(ch)
            total += (t - cur - 1) % 6 + 1
            cur = t
    return total


def run(text):
    out = subprocess.run([os.path.join(ROOT, "tools", "malbolge"), os.path.join(ROOT, "solution-part1.mb")],
                         input=text.encode(), capture_output=True, check=True)
    return out.stdout.decode()


def main():
    rnd = random.Random(2026)
    cases = ["roygbv\n", "vbgyor\n", "vvvvvv\n", "", "\n", "r", "o", "rrrr\r\n", "roygbv\r\nvbgyor\r\n"]
    cases += ["".join(rnd.choice(WAY) for _ in range(rnd.randint(1, 60))) + rnd.choice(["", "\n"]) for _ in range(40)]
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
