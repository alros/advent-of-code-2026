#!/usr/bin/env python3
"""Reference for day 9 part 2: all traces form one single circuit.

Model: every pair of neighbouring non-obstruction tiles shares a connection, on or off.
1. rules, through a work queue: a tile with 2 connections on has the others off; a tile with
   only 2 connections not off has both on; a connection joining the two ends of the same path
   piece is off unless it is the last one (partner[] holds the other end of each piece).
2. probing: a connection whose one value leads to a contradiction gets the other value.
3. depth-first search for what is left (branch on the most constrained tile, undo log),
   with a check that every tile can still reach every other; it goes on looking for a
   second solution to make sure the answer is unique.
--rules-only stops after step 1 and counts only the tiles it decided (this is what
solution-part2.i does).
Usage: reference-part2.py [--grid] [--rules-only] < input      (statistics on stderr)
"""
import sys
import time

CONN = {'|': (1, 0, 1, 0), '-': (0, 1, 0, 1), 'F': (0, 1, 1, 0),
        '7': (0, 0, 1, 1), 'L': (1, 1, 0, 0), 'J': (1, 0, 0, 1)}   # up right down left
SHAPE = {v: k for k, v in CONN.items()}
COST = {'|': 2, '-': 3, 'F': 5, '7': 7, 'L': 11, 'J': 13}


class Contradiction(Exception):
    pass


class Board:
    def __init__(self, g):
        self.g, self.h, self.w = g, len(g), len(g[0])
        h, w = self.h, self.w
        n = h * w
        self.open = [g[i // w][i % w] != '#' for i in range(n)]
        self.ncell = sum(self.open)
        self.cedge = [[-1] * 4 for _ in range(n)]      # tile -> connection per side
        self.ends = []                                 # connection -> its two tiles
        for i in range(n):
            if not self.open[i]:
                continue
            c = i % w
            if c + 1 < w and self.open[i + 1]:
                self.cedge[i][1] = self.cedge[i + 1][3] = len(self.ends)
                self.ends.append((i, i + 1))
            if i + w < n and self.open[i + w]:
                self.cedge[i][2] = self.cedge[i + w][0] = len(self.ends)
                self.ends.append((i, i + w))
        self.E = [-1] * len(self.ends)                 # -1 unknown, 0 off, 1 on
        self.deg = [0] * n
        self.unk = [sum(e >= 0 for e in self.cedge[i]) for i in range(n)]
        self.partner = list(range(n))
        self.on = 0
        self.trail = []
        self.stats = {'probe_fixed': 0, 'guesses': 0, 'backtracks': 0}

    # ------------------------------------------------------------ rules
    def set_edge(self, e, v, queue):
        if self.E[e] != -1:
            if self.E[e] != v:
                raise Contradiction
            return
        a, b = self.ends[e]
        self.E[e] = v
        self.trail.append((e,))
        self.unk[a] -= 1
        self.unk[b] -= 1
        if v == 1:
            self.deg[a] += 1
            self.deg[b] += 1
            self.on += 1
            pa, pb = self.partner[a], self.partner[b]
            if pa == b:                                   # closes a loop
                if self.on != self.ncell:
                    raise Contradiction
            else:
                for x, y in ((pa, pb), (pb, pa)):
                    self.trail.append((x, self.partner[x]))
                    self.partner[x] = y
                if self.on + 1 < self.ncell:              # the two new ends must not meet
                    for f in self.cedge[pa]:
                        if f >= 0 and self.E[f] == -1 and pb in self.ends[f]:
                            queue.append(-1 - f)
        queue.append(a)
        queue.append(b)

    def propagate(self, queue):
        E, cedge, deg, unk = self.E, self.cedge, self.deg, self.unk
        while queue:
            x = queue.pop()
            if x < 0:                                     # a connection to turn off
                self.set_edge(-1 - x, 0, queue)
                continue
            d, u = deg[x], unk[x]
            if d > 2 or d + u < 2:
                raise Contradiction
            if u and (d == 2 or d + u == 2):
                v = 0 if d == 2 else 1
                for e in cedge[x]:
                    if e >= 0 and E[e] == -1:
                        self.set_edge(e, v, queue)

    def undo(self, mark):
        while len(self.trail) > mark:
            t = self.trail.pop()
            if len(t) == 2:
                self.partner[t[0]] = t[1]
                continue
            e = t[0]
            a, b = self.ends[e]
            if self.E[e] == 1:
                self.deg[a] -= 1
                self.deg[b] -= 1
                self.on -= 1
            self.unk[a] += 1
            self.unk[b] += 1
            self.E[e] = -1

    def assign(self, e, v):
        """set and propagate; on contradiction everything is undone and False returned"""
        mark = len(self.trail)
        try:
            q = []
            self.set_edge(e, v, q)
            self.propagate(q)
            return True
        except Contradiction:
            self.undo(mark)
            return False

    # ------------------------------------------------------------ probing
    def probe(self):
        changed = True
        while changed:
            changed = False
            for e in range(len(self.E)):
                if self.E[e] != -1:
                    continue
                for v in (1, 0):
                    mark = len(self.trail)
                    if self.assign(e, v):
                        self.undo(mark)
                        continue
                    q = []
                    self.set_edge(e, 1 - v, q)            # may raise: a real contradiction
                    self.propagate(q)
                    self.stats['probe_fixed'] += 1
                    changed = True
                    break

    # ------------------------------------------------------------ search
    def connected(self):
        start = self.open.index(True)
        seen = bytearray(len(self.open))
        seen[start] = 1
        stack, n = [start], 1
        while stack:
            x = stack.pop()
            for e in self.cedge[x]:
                if e >= 0 and self.E[e] != 0:
                    a, b = self.ends[e]
                    y = b if a == x else a
                    if not seen[y]:
                        seen[y] = 1
                        n += 1
                        stack.append(y)
        return n == self.ncell

    def pick(self):
        best, be = 9, -1
        for x, es in enumerate(self.cedge):
            if self.unk[x] and self.deg[x] < 2:
                s = self.unk[x] - (2 - self.deg[x])       # spare choices
                if s < best:
                    best = s
                    be = next(e for e in es if e >= 0 and self.E[e] == -1)
                    if s == 0:
                        break
        return be

    def search(self, solutions, limit=2):
        self.probe()
        if not self.connected():
            return
        e = self.pick()
        if e < 0:
            if self.on == self.ncell:
                solutions.append(list(self.E))
            return
        self.stats['guesses'] += 1
        for v in (1, 0):
            mark = len(self.trail)
            try:
                q = []
                self.set_edge(e, v, q)
                self.propagate(q)
                self.search(solutions, limit)
            except Contradiction:
                pass
            self.undo(mark)
            if len(solutions) >= limit:
                return
            self.stats['backtracks'] += 1

    def rules(self):
        q = []
        for i in range(len(self.open)):
            ch = self.g[i // self.w][i % self.w]
            if ch in CONN:
                for d in range(4):
                    if CONN[ch][d] and self.cedge[i][d] < 0:
                        raise Contradiction
                    if self.cedge[i][d] >= 0:
                        self.set_edge(self.cedge[i][d], CONN[ch][d], q)
            if self.open[i]:
                q.append(i)
        self.propagate(q)
        self.stats['unknown_after_rules'] = self.E.count(-1)

    def solve(self):
        self.rules()
        mark = len(self.trail)
        self.probe()
        self.stats['unknown_after_probing'] = self.E.count(-1)
        self.undo(mark)
        sys.setrecursionlimit(100000)
        solutions = []
        self.search(solutions)
        return solutions

    def grid(self, sol):
        rows = []
        for r in range(self.h):
            row = ''
            for c in range(self.w):
                i = r * self.w + c
                if not self.open[i]:
                    row += '#'
                else:     # '.' when not decided (only with --rules-only)
                    row += SHAPE.get(tuple(int(e >= 0 and sol[e] == 1) for e in self.cedge[i]), '.')
            rows.append(row)
        return rows


def main():
    g = [l.rstrip('\r') for l in sys.stdin.read().split('\n') if l.strip()]
    t0 = time.time()
    b = Board(g)
    if '--rules-only' in sys.argv:
        b.rules()
        sols = [b.E]
    else:
        sols = b.solve()
    b.stats['solutions'] = len(sols) if len(sols) < 2 else '2 or more'
    b.stats['seconds'] = round(time.time() - t0, 1)
    print(b.stats, file=sys.stderr)
    if not sols:
        print('no solution')
        return
    rows = b.grid(sols[0])
    if '--grid' in sys.argv:
        print('\n'.join(rows))
    print(sum(COST[ch] * (1 + r + 1000 * c)
              for r, row in enumerate(rows) for c, ch in enumerate(row) if ch in COST))


main()
