#!/usr/bin/env python3
"""Random input for the plot: gen-plot-part2.py N SEED [SPAN].
Like the real input: some names are defined by several (consistent) lines, some
definitions are missing (only referenced names), and with a small SPAN labels
overlap.  Coordinates stay within SPAN x SPAN so the 1:1 map stays small."""
import random
import string
import sys

n, seed = int(sys.argv[1]), int(sys.argv[2])
span = int(sys.argv[3]) if len(sys.argv) > 3 else 120
rnd = random.Random(seed)
names, used = [], set()
while len(names) < n:
    s = "".join(rnd.choice(string.ascii_uppercase) for _ in range(rnd.randint(1, 5)))
    if s not in used:
        used.add(s)
        names.append(s)
pos = {}


def sgn(v):
    return (rnd.choice("+-") + "0") if v == 0 else "%+d" % v


def rule(i):
    name = names[i]
    if i == 0 or rnd.random() < 0.15:
        return "%s is at %d,%d" % ((name,) + pos[name])
    for _ in range(50):
        a, b = rnd.sample(names[:max(i, 2)], 2) if i >= 2 else (names[0], names[0])
        if a == name or b == name:
            continue
        if rnd.random() < 0.5:
            dx, dy = pos[name][0] - pos[a][0], pos[name][1] - pos[a][1]
            return "%s is %s,%s from %s" % (name, sgn(dx), sgn(dy), a)
        if a != b and pos[a][0] + pos[b][0] == 2 * pos[name][0] \
                and pos[a][1] + pos[b][1] == 2 * pos[name][1]:
            return "%s is between %s and %s" % (name, a, b)
    return "%s is at %d,%d" % ((name,) + pos[name])


for name in names:
    pos[name] = (rnd.randint(0, span), rnd.randint(0, span))
lines = [rule(i) for i in range(n)]
lines += [rule(rnd.randrange(1, n)) for _ in range(n // 5)]   # duplicate definitions
lines = [l for l in lines if rnd.random() > 0.15]                # missing definitions
rnd.shuffle(lines)
print("\n".join(lines))
