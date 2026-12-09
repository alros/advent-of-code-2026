#!/usr/bin/env python3
"""Random day 9 boards: usage gen-part1.py HEIGHT WIDTH SEED [DAMAGE%] [crlf|nonl|chaos|single]...

The board is cut into 2x2 blocks, each a small loop (F7/LJ) or an obstruction; random pairs of
neighbouring loops are merged (two parallel edges replaced by two crossing ones), so every
trace has exactly two connections. Odd sizes get an obstruction border on the last row/column.
Then each trace is damaged ('.') with the given probability (default 50%).
chaos: every tile is a random character instead (boards that may contradict themselves).
single: loops are merged until there is one circuit (part 2); fails if that is impossible."""
import random
import sys

h, w, seed = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
rest = sys.argv[4:]
damage = int(rest.pop(0)) / 100 if rest and rest[0].isdigit() else 0.5
styles = set(rest)
style = 'crlf' if 'crlf' in styles else 'nonl' if 'nonl' in styles else 'chaos' if 'chaos' in styles else ''
single = 'single' in styles
rnd = random.Random(seed)

edges = set()          # frozenset({(r, c), (r2, c2)})
parent = {}


def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


blocks = []
for br in range(0, h - 1, 2):
    for bc in range(0, w - 1, 2):
        if rnd.random() < (0.08 if single else 0.15):
            continue
        a, b, c, d = (br, bc), (br, bc + 1), (br + 1, bc + 1), (br + 1, bc)
        for e in ((a, b), (b, c), (c, d), (d, a)):
            edges.add(frozenset(e))
        for x in (a, b, c, d):
            parent[x] = a
        blocks.append((br, bc))

for _ in range(len(blocks) * (300 if single else 3)):
    r, c = rnd.randrange(h - 1), rnd.randrange(w - 1)
    if rnd.random() < 0.5:   # two horizontal edges one above the other -> two vertical
        p1, p2, q1, q2 = (r, c), (r, c + 1), (r + 1, c), (r + 1, c + 1)
    else:                    # two vertical edges side by side -> two horizontal
        p1, p2, q1, q2 = (r, c), (r + 1, c), (r, c + 1), (r + 1, c + 1)
    e1, e2 = frozenset((p1, p2)), frozenset((q1, q2))
    if e1 in edges and e2 in edges and find(p1) != find(q1):
        edges -= {e1, e2}
        edges |= {frozenset((p1, q1)), frozenset((p2, q2))}
        parent[find(p1)] = find(q1)

if single and len({find(x) for x in parent}) != 1:
    sys.exit('not a single circuit: obstructions split the board, try another seed')

SHAPE = {frozenset('UD'): '|', frozenset('LR'): '-', frozenset('DR'): 'F',
         frozenset('DL'): '7', frozenset('UR'): 'L', frozenset('UL'): 'J'}
g = [['#'] * w for _ in range(h)]
for r in range(h):
    for c in range(w):
        dirs = set()
        for d, (dr, dc) in zip('URDL', ((-1, 0), (0, 1), (1, 0), (0, -1))):
            if frozenset(((r, c), (r + dr, c + dc))) in edges:
                dirs.add(d)
        if dirs:
            g[r][c] = SHAPE[frozenset(dirs)]
            if rnd.random() < damage:
                g[r][c] = '.'

if style == 'chaos':
    g = [[rnd.choice('#.....|-F7LJ') for _ in range(w)] for _ in range(h)]
nl = '\r\n' if style == 'crlf' else '\n'
text = nl.join(''.join(row) for row in g) + nl
if style == 'nonl':
    text = text[:-len(nl)]
sys.stdout.buffer.write(text.encode())
