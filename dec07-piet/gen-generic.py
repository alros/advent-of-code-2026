#!/usr/bin/env python3
"""Random input for solution-generic: gen-generic.py N SEED [TARGET]
Line 1 is the target name (random unless given).  Like the real input: names are defined by zero,
one or several (consistent) lines, so many nodes can only be located by combining
lines (a linear system), and some cannot be located at all."""
import random
import string
import sys

n, seed = int(sys.argv[1]), int(sys.argv[2])
rnd = random.Random(seed)
names, used = [], set()
while len(names) < n:
    s = "".join(rnd.choice(string.ascii_uppercase) for _ in range(rnd.randint(1, 5)))
    if s not in used:
        used.add(s)
        names.append(s)
pos = {m: (rnd.randint(-500, 30000), rnd.randint(-500, 30000)) for m in names}


def sgn(v):
    return (rnd.choice("+-") + "0") if v == 0 else "%+d" % v


def rule(name):
    if rnd.random() < 0.12 or len(names) < 2:
        return "%s is at %d,%d" % ((name,) + pos[name])
    while True:
        a = rnd.choice(names)
        if a == name:
            continue
        if rnd.random() < 0.45:
            dx, dy = pos[name][0] - pos[a][0], pos[name][1] - pos[a][1]
            return "%s is %s,%s from %s" % (name, sgn(dx), sgn(dy), a)
        # between: pick b so that name is exactly halfway
        bx, by = 2 * pos[name][0] - pos[a][0], 2 * pos[name][1] - pos[a][1]
        b = next((m for m in names if pos[m] == (bx, by) and m not in (a, name)), None)
        if b is None:
            b = "".join(rnd.choice(string.ascii_uppercase) for _ in range(6))
            if b in pos:
                continue
            names.append(b)
            pos[b] = (bx, by)
        return "%s is between %s and %s" % ((name,) + ((a, b) if rnd.random() < 0.5 else (b, a)))


lines = []
for m in list(names[:n]):
    for _ in range(rnd.choice([0, 1, 1, 2, 2, 3])):
        lines.append(rule(m))
rnd.shuffle(lines)
t = rnd.choice(names[:n])
print(sys.argv[3] if len(sys.argv) > 3 else t)
print("\n".join(lines))
