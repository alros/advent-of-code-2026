#!/usr/bin/env python3
"""Checks intercal.py by running the C-INTERCAL system library (syslib.i, GPL, not included
here: pass its path) against Python arithmetic, plus a few direct operator checks.
usage: test-interpreter.py path/to/syslib.i"""
import io
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import intercal as ic  # noqa: E402

M16, M32 = 0xFFFF, 0xFFFFFFFF
fails = 0
passes = 0


def check(name, got, want):
    global fails, passes
    if got == want:
        passes += 1
    else:
        fails += 1
        print(f"FAIL {name}: got {got} want {want}")


# operators: examples from the esolangs page and the INTERCAL manual
check('select #12~#5', ic.select(12, 5), 2)
check('select #179~#201', ic.select(179, 201), 9)
check('mingle #65535$#0', ic.mingle(65535, 0), 0xAAAAAAAA)
check('mingle #0$#65535', ic.mingle(0, 65535), 0x55555555)
check('& #77', ic.unary('&', 77, 16), 4)
check('V #77', ic.unary('V', 77, 16), 32879)
check('? #77', ic.unary('?', 77, 16), 32875)

syslib = sys.argv[1]
WRAP = """
    DO (%d) NEXT
    PLEASE GIVE UP
"""


def call(label, inputs):
    with tempfile.NamedTemporaryFile('w', suffix='.i', delete=False) as f:
        f.write(WRAP % label)
        name = f.name
    try:
        m = ic.Machine(ic.load([name, syslib]), out=io.BytesIO(), inp=io.BytesIO())
    finally:
        os.unlink(name)
    for k, v in inputs.items():
        m.scalars[(k[0], int(k[1:]))] = v
    try:
        m.run()
    except ic.IntercalError as ex:
        return ex.code
    return m


def get(m, k):
    if isinstance(m, int):
        return ('error', m)
    return m.scalars.get((k[0], int(k[1:])), 0)


rnd = random.Random(1)
for _ in range(40):
    a, b = rnd.randrange(M16 + 1), rnd.randrange(M16 + 1)
    if rnd.random() < 0.3:
        a, b = a >> 8, b >> 8
    m = call(1009, {'.1': a, '.2': b})
    check(f'1009 {a}+{b}', (get(m, '.3'), get(m, '.4')),
          ((a + b) & M16, 1 if a + b <= M16 else 2))
    m = call(1000, {'.1': a, '.2': b})
    check(f'1000 {a}+{b}', get(m, '.3') if a + b <= M16 else m, (a + b) if a + b <= M16 else 0)      # E000: syslib's (1999) gibberish statement
    m = call(1010, {'.1': a, '.2': b})
    check(f'1010 {a}-{b}', get(m, '.3'), (a - b) & M16)
    m = call(1030, {'.1': a & 0xFF, '.2': b & 0xFF})
    check(f'1030 {a & 255}*{b & 255}', get(m, '.3'), (a & 255) * (b & 255))
    m = call(1040, {'.1': a, '.2': b or 1})
    check(f'1040 {a}/{b or 1}', get(m, '.3'), a // (b or 1))
    m = call(1530, {'.1': a, '.2': b})
    check(f'1530 {a}*{b}', get(m, ':1'), a * b)
    A, B = rnd.randrange(M32 + 1), rnd.randrange(M32 + 1)
    m = call(1509, {':1': A, ':2': B})
    check(f'1509 {A}+{B}', (get(m, ':3'), get(m, ':4')),
          ((A + B) & M32, 1 if A + B <= M32 else 2))
    m = call(1510, {':1': A, ':2': B})
    check(f'1510 {A}-{B}', get(m, ':3'), (A - B) & M32)
    m = call(1550, {':1': A, ':2': B >> rnd.randrange(32) or 1})
    d = B >> 0
    check(f'1550 {A}/..', isinstance(m, ic.Machine), True)
    if isinstance(m, ic.Machine):
        check(f'1550 {A}/{m.scalars[(":", 2)]}', get(m, ':3'), A // m.scalars[(':', 2)])
    a1, a2 = rnd.randrange(1 << 16), rnd.randrange(1 << 16)
    m = call(1549, {':1': a1, ':2': a2})
    check(f'1549 {a1}*{a2}', (get(m, ':3'), get(m, ':4')),
          ((a1 * a2) & M32, 1 if a1 * a2 <= M32 else 2))

# Turing tape: write "Hi\n" with READ OUT of an array, read it back with WRITE IN
prog = """
    DO ,1 <- #3
    DO ,1 SUB #1 <- #238
    DO ,1 SUB #2 <- #124
    PLEASE DO ,1 SUB #3 <- #70
    DO READ OUT ,1
    DO ,2 <- #4
    DO WRITE IN ,2
    PLEASE GIVE UP
"""
with tempfile.NamedTemporaryFile('w', suffix='.i', delete=False) as f:
    f.write(prog)
out = io.BytesIO()
m = ic.Machine(ic.load([f.name]), out=out, inp=io.BytesIO(b'Hi\n'))
os.unlink(f.name)
m.run()
check('READ OUT array', out.getvalue(), b'Hi\n')
check('WRITE IN array', m.arrays[(',', 2)][1], [72, (105 - 72) % 256, (10 - 105) % 256, 256])

print(f"passed {passes}, failed {fails}")
sys.exit(1 if fails else 0)
