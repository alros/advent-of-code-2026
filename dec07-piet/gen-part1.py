#!/usr/bin/env python3
"""Random puzzle: gen-part1.py N SEED.  Nodes are created in dependency order (so
the graph is acyclic), parents are mostly recent nodes (long dependency chains),
then the lines are shuffled.  The last node created is SHOVEL.  Coordinates may be
negative; "between" is only used when the midpoint is exact."""
import random
import string
import sys

n, seed = int(sys.argv[1]), int(sys.argv[2])
rnd = random.Random(seed)
names, used = [], {"SHOVEL"}
while len(names) < n:
    s = "".join(rnd.choice(string.ascii_uppercase + string.ascii_lowercase)
                for _ in range(rnd.randint(1, 6)))
    if s not in used:
        used.add(s)
        names.append(s)
names[-1] = "SHOVEL"
pos, lines = {}, []


def sgn(v):
    return (rnd.choice("+-") + "0") if v == 0 else "%+d" % v


def pick(i):
    return names[max(0, i - 1 - int(rnd.expovariate(0.3)))]


for i, name in enumerate(names):
    kind = rnd.random() if i else 0
    if kind < 0.15:
        x, y = rnd.randint(-2000, 30000), rnd.randint(-2000, 30000)
        lines.append("%s is at %d,%d" % (name, x, y))
    elif kind < 0.6:
        a = pick(i)
        dx, dy = rnd.choice([0, rnd.randint(-300, 300)]), rnd.randint(-300, 300)
        x, y = pos[a][0] + dx, pos[a][1] + dy
        lines.append("%s is %s,%s from %s" % (name, sgn(dx), sgn(dy), a))
    else:
        for _ in range(50):
            a, b = pick(i), pick(i)
            if a != b and (pos[a][0] + pos[b][0]) % 2 == 0 and (pos[a][1] + pos[b][1]) % 2 == 0:
                x, y = (pos[a][0] + pos[b][0]) // 2, (pos[a][1] + pos[b][1]) // 2
                lines.append("%s is between %s and %s" % (name, a, b))
                break
        else:
            x, y = rnd.randint(0, 30000), rnd.randint(0, 30000)
            lines.append("%s is at %d,%d" % (name, x, y))
    pos[name] = (x, y)
rnd.shuffle(lines)
print("\n".join(lines))
