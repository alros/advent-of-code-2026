#!/usr/bin/env python3
"""Random inputs for Dec 10 part 1.

    gen-part1.py REGIONS CELLS_H CELLS_W SEED [ROBOTS] [STRIPS] [crlf|nonl|cycles|shelters=N|solvable]

Each region is a perfect maze (a tree) of CELLS_H x CELLS_W cells drawn on a
(2*CELLS_H+1) x (2*CELLS_W+1) grid, optionally cut by walls into STRIPS side-by-side mazes like
the example.  Every strip gets ROBOTS robots and as many shelters (default 1) on random tiles,
so robots of one maze compete for the same shelters ('shelters=N': at least N shelters).  'cycles' knocks out extra walls (the
solution must then report an error), 'crlf' / 'nonl' change the line endings,
'solvable' redraws each region until part 2 has a solution.
"""
import random
import sys


def maze(rng, ch, cw, strips):
    H, W = 2 * ch + 1, 2 * cw + 1
    g = [['#'] * W for _ in range(H)]
    bounds = []
    cuts = sorted(rng.sample(range(1, cw), min(strips, cw) - 1)) if strips > 1 else []
    lo = 0
    for c in cuts + [cw]:
        bounds.append((lo, c))
        lo = c
    for lo, hi in bounds:
        start = (rng.randrange(ch), rng.randrange(lo, hi))
        seen = {start}
        stack = [start]
        g[2 * start[0] + 1][2 * start[1] + 1] = '.'
        while stack:
            y, x = stack[-1]
            opts = [(y + dy, x + dx) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))
                    if 0 <= y + dy < ch and lo <= x + dx < hi and (y + dy, x + dx) not in seen]
            if not opts:
                stack.pop()
                continue
            ny, nx = rng.choice(opts)
            g[y + ny + 1][x + nx + 1] = '.'
            g[2 * ny + 1][2 * nx + 1] = '.'
            seen.add((ny, nx))
            stack.append((ny, nx))
    return g, bounds


def region(rng, ch, cw, robots, strips, cycles, shelters=0):
    g, bounds = maze(rng, ch, cw, strips)
    for lo, hi in bounds:
        tiles = [(y, x) for y in range(len(g)) for x in range(2 * lo + 1, 2 * hi)
                 if g[y][x] == '.']
        k = min(robots, len(tiles) // 2)
        ns = min(max(k, shelters), len(tiles) - k)
        pick = rng.sample(tiles, k + ns)
        for y, x in pick[:k]:
            g[y][x] = '@'
        for y, x in pick[k:]:
            g[y][x] = 'S'
    if cycles:
        walls = [(y, x) for y in range(1, len(g) - 1) for x in range(1, len(g[0]) - 1)
                 if g[y][x] == '#' and (y + x) % 2 == 1
                 and g[y - 1][x] + g[y + 1][x] in ('..', '.@', '@.', '.S', 'S.', '@S', 'S@', '@@', 'SS')]
        for y, x in rng.sample(walls, min(len(walls), 1 + len(walls) // 10)):
            g[y][x] = '.'
    return [''.join(r) for r in g]


def solvable(reg):
    """Part 2: does one instruction sequence bring every robot onto a shelter?"""
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    ref2 = __import__('reference-part2')
    try:
        ref2.search(ref2.robots_tables(reg))
        return True
    except SystemExit:
        return False


def main():
    a = sys.argv[1:]
    n, ch, cw, seed = map(int, a[:4])
    robots = int(a[4]) if len(a) > 4 and a[4].isdigit() else 1
    strips = int(a[5]) if len(a) > 5 and a[5].isdigit() else 1
    flags = set(a[4:])
    shelters = max([int(f[9:]) for f in flags if f.startswith('shelters=')] or [0])
    rng = random.Random(seed)
    blocks = []
    for _ in range(n):
        while True:
            reg = region(rng, ch, cw, robots, strips, 'cycles' in flags, shelters)
            if 'solvable' not in flags or solvable(reg):
                break
        blocks.append('\n'.join(reg))
    text = '\n\n'.join(blocks) + '\n'
    if 'nonl' in flags:
        text = text.rstrip('\n')
    if 'crlf' in flags:
        text = text.replace('\n', '\r\n')
    sys.stdout.buffer.write(text.encode())


if __name__ == '__main__':
    main()
