#!/usr/bin/env python3
"""A small Piet interpreter (stdlib only), npiet-compatible semantics.

usage: python3 piet.py [--codel N] [--trace] [--steps] program.png < input

- 20 standard colours + white/black; any other colour is treated as white.
- Blocked moves: toggle CC, then rotate DP clockwise, alternating, 8 attempts.
- White: slide straight; when blocked toggle CC + rotate DP clockwise; a
  repeated (codel, DP) while sliding halts the program.
- Stack underflow / bad roll depth / division by zero: command ignored.
- in(char) at end of input: nothing is pushed (like npiet).
- Unbounded integers; div is floor division, mod takes the divisor's sign.
"""
import sys
import zlib
import struct

HUES = [  # light, normal, dark
    ((0xFF, 0xC0, 0xC0), (0xFF, 0x00, 0x00), (0xC0, 0x00, 0x00)),  # red
    ((0xFF, 0xFF, 0xC0), (0xFF, 0xFF, 0x00), (0xC0, 0xC0, 0x00)),  # yellow
    ((0xC0, 0xFF, 0xC0), (0x00, 0xFF, 0x00), (0x00, 0xC0, 0x00)),  # green
    ((0xC0, 0xFF, 0xFF), (0x00, 0xFF, 0xFF), (0x00, 0xC0, 0xC0)),  # cyan
    ((0xC0, 0xC0, 0xFF), (0x00, 0x00, 0xFF), (0x00, 0x00, 0xC0)),  # blue
    ((0xFF, 0xC0, 0xFF), (0xFF, 0x00, 0xFF), (0xC0, 0x00, 0xC0)),  # magenta
]
WHITE, BLACK = -1, -2
RGB2COLOR = {rgb: h * 3 + l for h in range(6) for l, rgb in enumerate(HUES[h])}
RGB2COLOR[(255, 255, 255)] = WHITE
RGB2COLOR[(0, 0, 0)] = BLACK

OPS = [["nop", "push", "pop"], ["add", "sub", "mul"], ["div", "mod", "not"],
       ["greater", "pointer", "switch"], ["dup", "roll", "in_num"],
       ["in_char", "out_num", "out_char"]]
NOP, HALT = 0, -1
DX = (1, 0, -1, 0)
DY = (0, 1, 0, -1)


def read_png(path):
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit("not a PNG file: " + path)
    pos, idat, plte = 8, b"", None
    while pos < len(data):
        n, typ = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        pos += 12 + n
        if typ == b"IHDR":
            w, h, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
        elif typ == b"PLTE":
            plte = [tuple(body[i:i + 3]) for i in range(0, len(body), 3)]
        elif typ == b"IDAT":
            idat += body
    if depth != 8 or interlace or ctype not in (2, 3, 6):
        raise SystemExit("only 8-bit non-interlaced RGB/RGBA/paletted PNGs are supported")
    bpp = {2: 3, 3: 1, 6: 4}[ctype]
    raw = zlib.decompress(idat)
    stride = w * bpp
    rows, prev, p = [], bytearray(stride), 0
    for _ in range(h):
        f = raw[p]
        line = bytearray(raw[p + 1:p + 1 + stride])
        p += 1 + stride
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if f == 1:
                line[i] = (line[i] + a) & 255
            elif f == 2:
                line[i] = (line[i] + b) & 255
            elif f == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        rows.append(line)
        prev = line
    px = []
    for line in rows:
        if ctype == 3:
            px.append([plte[v] for v in line])
        else:
            px.append([tuple(line[i:i + 3]) for i in range(0, stride, bpp)])
    return px


def write_png(path, pixels, scale=1):
    """pixels: list of rows of (r, g, b); each pixel becomes a scale x scale square.
    Written as an indexed-colour PNG (Piet uses at most 20 colours + white + black)."""
    palette = sorted({px for row in pixels for px in row})
    index = {c: i for i, c in enumerate(palette)}
    rows = []
    for row in pixels:
        line = b"\x00" + bytes(index[px] for px in row for _ in range(scale))
        rows.extend([line] * scale)
    h, w = len(pixels) * scale, len(pixels[0]) * scale

    def chunk(t, b):
        return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 3, 0, 0, 0))
                + chunk(b"PLTE", bytes(c for rgb in palette for c in rgb))
                + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))


class Program:
    def __init__(self, pixels, codel=1):
        self.h = len(pixels) // codel
        self.w = len(pixels[0]) // codel
        self.grid = [[RGB2COLOR.get(pixels[y * codel][x * codel], WHITE) for x in range(self.w)]
                     for y in range(self.h)]
        self._blocks()
        self.memo = {}

    def _blocks(self):
        w, h, g = self.w, self.h, self.grid
        self.bid = [[-1] * w for _ in range(h)]
        self.bcolor, self.bsize, self.exits = [], [], []
        for y0 in range(h):
            for x0 in range(w):
                if self.bid[y0][x0] >= 0 or g[y0][x0] < 0:
                    continue
                b, col = len(self.bcolor), g[y0][x0]
                todo, cells = [(x0, y0)], []
                self.bid[y0][x0] = b
                while todo:
                    x, y = todo.pop()
                    cells.append((x, y))
                    for d in range(4):
                        nx, ny = x + DX[d], y + DY[d]
                        if 0 <= nx < w and 0 <= ny < h and self.bid[ny][nx] < 0 and g[ny][nx] == col:
                            self.bid[ny][nx] = b
                            todo.append((nx, ny))
                ex = []
                for dp in range(4):
                    key = [lambda c: c[0], lambda c: c[1], lambda c: -c[0], lambda c: -c[1]][dp]
                    m = max(key(c) for c in cells)
                    edge = [c for c in cells if key(c) == m]
                    # CC left/right relative to DP
                    if dp == 0:
                        pair = (min(edge, key=lambda c: c[1]), max(edge, key=lambda c: c[1]))
                    elif dp == 1:
                        pair = (max(edge, key=lambda c: c[0]), min(edge, key=lambda c: c[0]))
                    elif dp == 2:
                        pair = (max(edge, key=lambda c: c[1]), min(edge, key=lambda c: c[1]))
                    else:
                        pair = (min(edge, key=lambda c: c[0]), max(edge, key=lambda c: c[0]))
                    ex.append(pair)
                self.bcolor.append(col)
                self.bsize.append(len(cells))
                self.exits.append(ex)

    def color(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.grid[y][x]
        return BLACK

    def step(self, b, dp, cc):
        """-> (opcode, new block, dp, cc) or None to halt. Memoized."""
        key = (b, dp, cc)
        r = self.memo.get(key)
        if r is not None:
            return r
        r = self._step(b, dp, cc)
        self.memo[key] = r
        return r

    def _step(self, b, dp, cc):
        for attempt in range(8):
            x, y = self.exits[b][dp][cc]
            nx, ny = x + DX[dp], y + DY[dp]
            c = self.color(nx, ny)
            if c == BLACK:
                if attempt % 2 == 0:
                    cc ^= 1
                else:
                    dp = (dp + 1) % 4
                continue
            if c == WHITE:
                seen = set()
                while True:
                    if (nx, ny, dp) in seen:
                        return False  # white loop: halt
                    seen.add((nx, ny, dp))
                    c = self.color(nx + DX[dp], ny + DY[dp])
                    if c == BLACK:
                        cc ^= 1
                        dp = (dp + 1) % 4
                    elif c == WHITE:
                        nx, ny = nx + DX[dp], ny + DY[dp]
                    else:
                        nx, ny = nx + DX[dp], ny + DY[dp]
                        return (NOP, self.bid[ny][nx], dp, cc)
            c0 = self.bcolor[b]
            op = ((c // 3 - c0 // 3) % 6) * 3 + (c % 3 - c0 % 3) % 3
            return (op, self.bid[ny][nx], dp, cc)
        return False


def run(prog, inp, out, trace=False, max_steps=None):
    """opcode = hue_step*3 + lightness_step:
    0 nop 1 push 2 pop 3 add 4 sub 5 mul 6 div 7 mod 8 not 9 greater 10 pointer
    11 switch 12 dup 13 roll 14 in_num 15 in_char 16 out_num 17 out_char"""
    s = []
    push, pop = s.append, s.pop
    ipos = 0
    b, dp, cc = prog.bid[0][0], 0, 0
    if b < 0:
        raise SystemExit("top-left codel must be coloured")
    steps = 0
    step, bsize = prog.step, prog.bsize
    while True:
        r = step(b, dp, cc)
        if not r:
            break
        op, nb, dp, cc = r
        if trace:
            sys.stderr.write("%-8s blk=%d %s\n" % (OPS[op // 3][op % 3], b, s[-8:]))
        steps += 1
        if max_steps and steps > max_steps:
            break
        if op < 9:
            if op == 1:
                push(bsize[b])
            elif op == 2:
                if s:
                    pop()
            elif op == 3:
                if len(s) >= 2:
                    a = pop()
                    s[-1] += a
            elif op == 4:
                if len(s) >= 2:
                    a = pop()
                    s[-1] -= a
            elif op == 5:
                if len(s) >= 2:
                    a = pop()
                    s[-1] *= a
            elif op == 6:
                if len(s) >= 2 and s[-1]:
                    a = pop()
                    s[-1] //= a
            elif op == 7:
                if len(s) >= 2 and s[-1]:
                    a = pop()
                    s[-1] %= a
            elif op == 8:
                if s:
                    s[-1] = 0 if s[-1] else 1
        elif op == 12:
            if s:
                push(s[-1])
        elif op == 13:
            if len(s) >= 2:
                n, d = s[-1], s[-2]
                if 0 <= d <= len(s) - 2:
                    del s[-2:]
                    if d > 0:
                        n %= d
                        if n == 1:
                            x = pop()
                            s.insert(len(s) - d + 1, x)
                        elif n == d - 1:
                            push(s.pop(len(s) - d))
                        elif n:
                            s[-d:] = s[-n:] + s[-d:-n]
        elif op == 9:
            if len(s) >= 2:
                a = pop()
                s[-1] = 1 if s[-1] > a else 0
        elif op == 10:
            if s:
                dp = (dp + pop()) % 4
        elif op == 11:
            if s:
                cc = (cc + pop()) % 2
        elif op == 15:
            if ipos < len(inp):
                push(inp[ipos])
                ipos += 1
        elif op == 16:
            if s:
                out.write(str(pop()))
        elif op == 17:
            if s:
                out.write(chr(pop()))
        elif op == 14:
            j = ipos
            while j < len(inp) and chr(inp[j]).isspace():
                j += 1
            k = j + (1 if j < len(inp) and inp[j] in b"+-" else 0)
            while k < len(inp) and 48 <= inp[k] <= 57:
                k += 1
            try:
                push(int(inp[j:k]))
                ipos = k
            except ValueError:
                pass
        b = nb
    return steps, s


def main():
    args = sys.argv[1:]
    codel, trace, show_steps = 1, False, False
    while args and args[0].startswith("--"):
        a = args.pop(0)
        if a == "--codel":
            codel = int(args.pop(0))
        elif a == "--trace":
            trace = True
        elif a == "--steps":
            show_steps = True
        else:
            raise SystemExit(__doc__)
    if len(args) != 1:
        raise SystemExit(__doc__)
    prog = Program(read_png(args[0]), codel)
    inp = sys.stdin.buffer.read()
    steps, _ = run(prog, inp, sys.stdout, trace)
    sys.stdout.flush()
    if show_steps:
        sys.stderr.write("steps: %d\n" % steps)


if __name__ == "__main__":
    main()
