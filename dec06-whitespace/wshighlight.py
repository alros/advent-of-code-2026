"""Render a Whitespace program as a PNG (used by `ws.py --highlight-to-png`).

- every space is a light red cell, every tab a light blue cell 5 spaces wide,
  every linefeed a light grey cell at the end of its line;
- every instruction is outlined in the colour of its kind (legend at the bottom);
  an instruction that crosses a linefeed gets one outline per line;
- any other byte (a comment) is a white cell with a grey dot.
No dependencies: the PNG is written with zlib and a tiny built-in font.
"""
import struct
import zlib

CELL_W, CELL_H = 8, 14          # one column, one line
TAB_COLS = 5
MARGIN = 10
INSET, BORDER = 1, 2            # outline geometry inside the cells

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
SPACE_BG = (255, 196, 196)      # light red
TAB_BG = (190, 215, 255)        # light blue
LF_BG = (222, 222, 222)
COMMENT_DOT = (160, 160, 160)

# one colour per instruction kind; the most frequent kinds get the most distinct ones
HEX = {
    "push": "e6194b", "load": "4363d8", "store": "800000", "add": "f032e6",
    "sub": "9a6324", "jz": "f58231", "jn": "3cb44b", "call": "911eb4",
    "jmp": "808000", "label": "000000", "dup": "469990", "swap": "42d4f4",
    "ret": "a9a9a9", "mul": "c9a800", "copy": "000075", "drop": "7cb800",
    "end": "ff69b4", "outn": "5f5f5f", "outc": "b8860b", "mod": "00bfa5",
    "readc": "c71585", "slide": "6a5acd", "div": "dc143c", "readn": "2f4f4f",
}
OPS = ["push", "dup", "copy", "swap", "drop", "slide",
       "add", "sub", "mul", "div", "mod", "store", "load",
       "label", "call", "jmp", "jz", "jn", "ret", "end",
       "outc", "outn", "readc", "readn"]
COLORS = {op: tuple(int(HEX[op][i:i + 2], 16) for i in (0, 2, 4)) for op in OPS}
assert len(set(COLORS.values())) == len(OPS)

FONT = {  # 5x7 capitals, enough for the legend
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    " ": ["....."] * 7,
}


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = [bytearray(WHITE * w) for _ in range(h)]

    def rect(self, x0, y0, x1, y1, col):           # filled, end-exclusive
        x0, y0 = max(x0, 0), max(y0, 0)
        x1, y1 = min(x1, self.w), min(y1, self.h)
        if x0 >= x1:
            return
        run = bytes(col) * (x1 - x0)
        for y in range(y0, y1):
            self.px[y][3 * x0:3 * x1] = run

    def outline(self, x0, y0, x1, y1, col, t):
        self.rect(x0, y0, x1, y0 + t, col)
        self.rect(x0, y1 - t, x1, y1, col)
        self.rect(x0, y0, x0 + t, y1, col)
        self.rect(x1 - t, y0, x1, y1, col)

    def text(self, x, y, s, col, scale=2):
        for ch in s.upper():
            glyph = FONT.get(ch, FONT[" "])
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == "#":
                        self.rect(x + gx * scale, y + gy * scale,
                                  x + (gx + 1) * scale, y + (gy + 1) * scale, col)
            x += 6 * scale

    def png(self):
        raw = b"".join(b"\x00" + bytes(row) for row in self.px)

        def chunk(kind, data):
            return (struct.pack(">I", len(data)) + kind + data
                    + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))
        return (b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9))
                + chunk(b"IEND", b""))


def _darker(col, f=0.8):
    return tuple(int(c * f) for c in col)


def render(src, spans, out_path):
    """src: program text; spans: [(name, start, end)] over the significant
    characters (space/tab/LF only, end exclusive), as produced by ws.parse."""
    # layout every character of the file: (line, col, width_in_cols, kind)
    cells, sig_pos = [], []      # sig_pos[k] = index in cells of k-th significant char
    line = col = max_cols = 0
    for ch in src:
        if ch == "\t":
            cells.append((line, col, TAB_COLS, "tab"))
            col += TAB_COLS
        elif ch == " ":
            cells.append((line, col, 1, "space"))
            col += 1
        elif ch == "\n":
            cells.append((line, col, 1, "lf"))
            col += 1
        else:
            cells.append((line, col, 1, "other"))
            col += 1
        if ch in " \t\n":
            sig_pos.append(len(cells) - 1)
        max_cols = max(max_cols, col)
        if ch == "\n":
            line, col = line + 1, 0
    n_lines = line + (1 if col else 0)

    # legend layout
    legend = [("space", SPACE_BG, True), ("tab", TAB_BG, True), ("lf", LF_BG, True)]
    used = []
    for name, _, _ in spans:
        if name not in used:
            used.append(name)
    legend += [(op, COLORS[op], False) for op in OPS if op in used]
    item_w, item_h = 120, 26
    code_w = max_cols * CELL_W
    width = max(code_w, 4 * item_w) + 2 * MARGIN
    per_row = max(1, (width - 2 * MARGIN) // item_w)
    legend_h = ((len(legend) + per_row - 1) // per_row) * item_h
    code_h = n_lines * CELL_H
    height = MARGIN + code_h + 2 * MARGIN + legend_h + MARGIN

    cv = Canvas(width, height)
    ox, oy = MARGIN, MARGIN

    # backgrounds
    for ln, c, w, kind in cells:
        x0, y0 = ox + c * CELL_W, oy + ln * CELL_H
        x1, y1 = x0 + w * CELL_W, y0 + CELL_H
        if kind == "other":
            cv.rect(x0 + CELL_W // 2 - 1, y0 + CELL_H // 2 - 1,
                    x0 + CELL_W // 2 + 1, y0 + CELL_H // 2 + 1, COMMENT_DOT)
            continue
        bg = {"space": SPACE_BG, "tab": TAB_BG, "lf": LF_BG}[kind]
        cv.rect(x0, y0, x1, y1, bg)
        cv.rect(x0, y0, x0 + 1, y1, _darker(bg))        # separator between characters

    # instruction outlines, one per line the instruction touches
    for name, start, end in spans:
        col = COLORS[name]
        per_line = {}
        for k in range(start, end):
            ln, c, w, _ = cells[sig_pos[k]]
            a, b = per_line.get(ln, (c, c + w))
            per_line[ln] = (min(a, c), max(b, c + w))
        for ln, (a, b) in per_line.items():
            x0, y0 = ox + a * CELL_W + INSET, oy + ln * CELL_H + INSET
            x1, y1 = ox + b * CELL_W - INSET, oy + (ln + 1) * CELL_H - INSET
            cv.outline(x0, y0, x1, y1, col, BORDER)

    # legend
    ly = oy + code_h + 2 * MARGIN
    cv.rect(MARGIN, ly - MARGIN, width - MARGIN, ly - MARGIN + 1, (200, 200, 200))
    for i, (name, col, filled) in enumerate(legend):
        x = MARGIN + (i % per_row) * item_w
        y = ly + (i // per_row) * item_h
        if filled:
            cv.rect(x, y + 2, x + 18, y + 18, col)
        else:
            cv.outline(x, y + 2, x + 18, y + 18, col, 3)
        cv.text(x + 26, y + 3, name, BLACK if filled else col)

    with open(out_path, "wb") as f:
        f.write(cv.png())
