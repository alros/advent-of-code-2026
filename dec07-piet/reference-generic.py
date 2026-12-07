#!/usr/bin/env python3
"""Reference for solution-generic: reference-generic.py TARGET < input

Every line is an equation that must hold, and a name can appear in many lines:
    N is at x,y            N = (x,y)
    B is dx,dy from A      B - A = d
    C is between A and B   2C - A - B = 0
Starting from TARGET, take every line reachable through shared names (all its
dependencies, in every direction), then solve that linear system exactly
(Gauss-Jordan with fractions, x and y share the coefficients).  TARGET is located
iff it is a pivot whose reduced row has no free variables.
Prints "x,y" or "cannot locate TARGET".
"""
import sys
from fractions import Fraction

target = sys.argv[1]
eqs = []  # ({name: coef}, (kx, ky))
for line in sys.stdin.read().splitlines():
    w = line.split()
    if not w:
        continue
    if w[2] == "at":
        terms, k = [(w[0], 1)], tuple(map(int, w[3].split(",")))
    elif w[2] == "between":
        terms, k = [(w[0], 2), (w[3], -1), (w[5], -1)], (0, 0)
    else:
        terms, k = [(w[0], 1), (w[4], -1)], tuple(map(int, w[2].split(",")))
    co = {}
    for n, c in terms:
        co[n] = co.get(n, 0) + c
    eqs.append((co, k))

# the target's component
seen, todo, comp = {target}, [target], []
used = [False] * len(eqs)
while todo:
    n = todo.pop()
    for i, (co, _) in enumerate(eqs):
        if not used[i] and n in co:
            used[i] = True
            for m in co:
                if m not in seen:
                    seen.add(m)
                    todo.append(m)
rows = [eqs[i] for i in range(len(eqs)) if used[i]]

piv = {}  # pivot name -> ({name: Fraction}, [kx, ky]) in reduced row echelon form
for co, k in rows:
    co = {n: Fraction(c) for n, c in co.items() if c}
    k = [Fraction(k[0]), Fraction(k[1])]
    for p in [n for n in co if n in piv]:
        f = co.get(p, 0)
        if f:
            pr, pk = piv[p]
            for n, c in pr.items():
                co[n] = co.get(n, 0) - f * c
            k = [k[0] - f * pk[0], k[1] - f * pk[1]]
            co = {n: c for n, c in co.items() if c}
    if not co:
        continue  # redundant (or contradictory) line
    p = next(iter(co))
    f = co[p]
    co = {n: c / f for n, c in co.items()}
    k = [k[0] / f, k[1] / f]
    for q, (qr, qk) in piv.items():
        g = qr.get(p, 0)
        if g:
            for n, c in co.items():
                qr[n] = qr.get(n, 0) - g * c
            for n in [n for n, c in qr.items() if not c]:
                del qr[n]
            qk[0] -= g * k[0]
            qk[1] -= g * k[1]
    piv[p] = (co, k)

if target in piv and len(piv[target][0]) == 1:
    x, y = piv[target][1]
    print("%d,%d" % (x // 1, y // 1))
else:
    print("cannot locate %s" % target)
