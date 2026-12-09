#!/usr/bin/env python3
"""Animated GIF of part 2 being solved: animate-part2.py [input] [output.gif]
(default input.txt, part2.gif; plain Python, no libraries).

It replays solution-part2.i step by step: the connections from the input, the pass that joins
the path pieces, then the row-major passes of the two rules (two connections per tile, no early
loop). Every pass is cut into a few frames (a band of rows each), so the sweeps are visible.
Each tile is 3x3 pixels showing its shape:
  green  - solved (all four connections decided)
  yellow - changed in the last 5 frames
  grey   - still damaged (with the connections already decided)
  dark   - obstruction
At the end the whole map is green for a few seconds.
"""
import sys

BANDS = 4                 # frames per pass
RECENT = 5                # frames a change stays yellow
DELAY = 12                # hundredths of a second per frame
FINAL_HOLD = 400          # hundredths of a second on the finished map

CONN = {'|': (1, 0, 1, 0), '-': (0, 1, 0, 1), 'F': (0, 1, 1, 0),
        '7': (0, 0, 1, 1), 'L': (1, 1, 0, 0), 'J': (1, 0, 0, 1)}   # up right down left
OFF, UNK, ON = 0, 1, 3


class Solver:
    """The algorithm of solution-part2.i, with a hook to record changed tiles."""

    def __init__(self, g):
        self.g = g
        self.h, self.w = len(g), len(g[0])
        H, W = self.h + 2, self.w + 2                 # border of obstructions
        self.code = [['#'] * W for _ in range(H)]
        for r in range(self.h):
            for c in range(self.w):
                self.code[r + 1][c + 1] = g[r][c]
        self.he = [[OFF] * W for _ in range(H)]       # connection right of r c
        self.ve = [[OFF] * W for _ in range(H)]       # connection below r c
        self.partner = {}
        self.left = sum(ch != '#' for row in g for ch in row)   # tiles minus connections on
        self.changed = set()

        def says(ch, side):
            if ch == '#':
                return OFF
            if ch == '.':
                return UNK
            return ON if CONN[ch][side] else OFF

        def combine(a, b):
            if a == OFF or b == OFF:
                return OFF
            return ON if ON in (a, b) else UNK

        for r in range(1, H - 1):
            for c in range(1, W - 1):
                self.partner[(r, c)] = (r, c)
                self.he[r][c - 1] = combine(says(self.code[r][c - 1], 1), says(self.code[r][c], 3))
                self.ve[r - 1][c] = combine(says(self.code[r - 1][c], 2), says(self.code[r][c], 0))

    def edges(self, r, c):
        return (self.ve[r - 1][c], self.he[r][c], self.ve[r][c], self.he[r][c - 1])

    def set_off(self, kind, r, c):
        arr = self.he if kind == 'h' else self.ve
        if arr[r][c] == UNK:
            arr[r][c] = OFF
            self.touch(kind, r, c)

    def touch(self, kind, r, c):
        self.changed.add((r, c))
        self.changed.add((r, c + 1) if kind == 'h' else (r + 1, c))

    def connect(self, kind, r, c):
        """(800): turn on, join the pieces, maybe turn off the connection between the ends"""
        a, b = (r, c), ((r, c + 1) if kind == 'h' else (r + 1, c))
        (self.he if kind == 'h' else self.ve)[r][c] = ON
        self.touch(kind, r, c)
        self.left -= 1
        pa, pb = self.partner[a], self.partner[b]
        self.partner[pa] = pb
        self.partner[pb] = pa
        if self.left > 1:
            (ra, ca), (rb, cb) = pa, pb
            if ra == rb and cb == ca + 1:
                self.set_off('h', ra, ca)
            if ra == rb and ca == cb + 1:
                self.set_off('h', ra, cb)
            if ca == cb and rb == ra + 1:
                self.set_off('v', ra, ca)
            if ca == cb and ra == rb + 1:
                self.set_off('v', rb, ca)

    def join_pass(self):
        for r in range(1, self.h + 1):
            for c in range(1, self.w + 1):
                if self.he[r][c] == ON:
                    self.connect('h', r, c)
                if self.ve[r][c] == ON:
                    self.connect('v', r, c)

    def rule_rows(self, r0, r1):
        """one band of a rules pass; returns whether something changed"""
        any_change = False
        for r in range(r0, r1):
            for c in range(1, self.w + 1):
                e = self.edges(r, c)
                on = sum(x == ON for x in e)
                possible = sum(x != OFF for x in e)
                if on == 2 and possible > 2:
                    self.set_off('v', r - 1, c)
                    self.set_off('h', r, c)
                    self.set_off('v', r, c)
                    self.set_off('h', r, c - 1)
                    any_change = True
                elif possible == 2 and on < 2:
                    for kind, rr, cc, x in (('v', r - 1, c, e[0]), ('h', r, c, e[1]),
                                            ('v', r, c, e[2]), ('h', r, c - 1, e[3])):
                        if x == UNK:
                            self.connect(kind, rr, cc)
                    any_change = True
        return any_change

    def solved(self, r, c):
        return UNK not in self.edges(r, c)

    def total(self):
        shapes = {CONN[k]: k for k in CONN}
        price = {'|': 2, '-': 3, 'F': 5, '7': 7, 'L': 11, 'J': 13}
        t = 0
        for r in range(1, self.h + 1):
            for c in range(1, self.w + 1):
                key = tuple(int(x == ON) for x in self.edges(r, c))
                if key in shapes:
                    t += price[shapes[key]] * (r + 1000 * (c - 1))
        return t


# ---------------------------------------------------------------- drawing

PALETTE = [
    (13, 17, 23),      # 0 background
    (48, 54, 61),      # 1 obstruction
    (110, 118, 129),   # 2 damaged, not solved
    (46, 160, 67),     # 3 solved
    (227, 179, 65),    # 4 recently changed
    (240, 246, 252),   # 5 text (unused)
    (0, 0, 0), (0, 0, 0),
]
CELL = 3


def render(s, age, final=False):
    h, w = s.h, s.w
    W, H = w * CELL, h * CELL
    px = bytearray(W * H)
    for r in range(1, h + 1):
        for c in range(1, w + 1):
            x0, y0 = (c - 1) * CELL, (r - 1) * CELL
            if s.code[r][c] == '#':
                for dy in range(CELL):
                    for dx in range(CELL):
                        px[(y0 + dy) * W + x0 + dx] = 1
                continue
            if final:
                col = 3
            elif (r, c) in age:
                col = 4
            elif s.solved(r, c):
                col = 3
            else:
                col = 2
            e = s.edges(r, c)
            px[(y0 + 1) * W + x0 + 1] = col
            for (dx, dy), x in zip(((1, 0), (2, 1), (1, 2), (0, 1)), e):
                if x == ON:
                    px[(y0 + dy) * W + x0 + dx] = col
    return W, H, px


# ---------------------------------------------------------------- GIF writer

def lzw(data, min_size=3):
    clear, eoi = 1 << min_size, (1 << min_size) + 1
    out, bits, nbits = bytearray(), 0, 0
    size = min_size + 1

    def emit(code):
        nonlocal bits, nbits
        bits |= code << nbits
        nbits += size
        while nbits >= 8:
            out.append(bits & 255)
            bits >>= 8
            nbits -= 8

    table = {bytes([i]): i for i in range(clear)}
    nxt = eoi + 1
    emit(clear)
    cur = b''
    for b in data:
        cand = cur + bytes([b])
        if cand in table:
            cur = cand
            continue
        emit(table[cur])
        if nxt < 4096:
            table[cand] = nxt
            nxt += 1
            if nxt > (1 << size) and size < 12:
                size += 1
        else:
            emit(clear)
            table = {bytes([i]): i for i in range(clear)}
            nxt, size = eoi + 1, min_size + 1
        cur = bytes([b])
    if cur:
        emit(table[cur])
    emit(eoi)
    if nbits:
        out.append(bits & 255)
    return bytes(out)


def write_gif(path, W, H, frames):
    """frames: list of (pixels, delay in 1/100 s)"""
    out = bytearray(b'GIF89a')
    out += W.to_bytes(2, 'little') + H.to_bytes(2, 'little')
    out += bytes([0xF2, 0, 0])                       # global table, 8 colours
    for rgb in PALETTE:
        out += bytes(rgb)
    out += b'\x21\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00'   # loop forever
    for px, delay in frames:
        out += b'\x21\xf9\x04\x00' + delay.to_bytes(2, 'little') + b'\x00\x00'
        out += b'\x2c\x00\x00\x00\x00' + W.to_bytes(2, 'little') + H.to_bytes(2, 'little') + b'\x00'
        data = lzw(px)
        out += b'\x03'
        for i in range(0, len(data), 255):
            chunk = data[i:i + 255]
            out += bytes([len(chunk)]) + chunk
        out += b'\x00'
    out += b'\x3b'
    with open(path, 'wb') as f:
        f.write(out)
    return len(out)


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else 'input.txt'
    dst = sys.argv[2] if len(sys.argv) > 2 else 'part2.gif'
    g = [l.rstrip('\r') for l in open(src).read().split('\n') if l.strip()]
    s = Solver(g)
    frames, history = [], []

    def snap():
        history.append(set(s.changed))
        s.changed.clear()
        recent = set().union(*history[-RECENT:])
        W, H, px = render(s, recent)
        frames.append((px, DELAY))
        return W, H

    W, H = snap()                       # the input as given
    s.join_pass()
    snap()
    passes = 0
    while True:
        passes += 1
        changed = False
        step = -(-s.h // BANDS)
        for b in range(BANDS):
            r0 = 1 + b * step
            changed |= s.rule_rows(r0, min(r0 + step, s.h + 1))
            snap()
        if not changed:
            break
    for _ in range(RECENT):            # let the last yellow fade
        snap()
    _, _, px = render(s, set(), final=True)
    frames.append((px, FINAL_HOLD))
    unsolved = sum(not s.solved(r, c) for r in range(1, s.h + 1) for c in range(1, s.w + 1)
                   if s.code[r][c] != '#')
    size = write_gif(dst, W, H, frames)
    print(f"{passes} passes, {len(frames)} frames, {W}x{H}, {size // 1024} KiB, "
          f"unsolved tiles {unsolved}, total {s.total()}")


main()
