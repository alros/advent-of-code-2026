#!/usr/bin/env python3
"""Render an animated GIF of solution-part1.bf running on an input.

    python3 animate-part1.py [input] [out.gif]     (needs Pillow)

Steps the program with a Python copy of befunge.c's semantics. The first steps
get one frame each, then the frames speed up geometrically to the end; cells
executed between two frames are drawn as a fading trail. The header shows the
display (cell (5,99) of fungespace), the buttons of the current combination
and the running sum of distinct values.
"""
import re, sys
from PIL import Image, ImageDraw, ImageFont

SRC = "solution-part1.bf"
inp = sys.argv[1] if len(sys.argv) > 1 else "examples-part1/4268.txt"
out = sys.argv[2] if len(sys.argv) > 2 else "animation-part1.gif"
text = open(inp).read()
labels = re.findall(r"\[[^\]]*\]", text)
lines = open(SRC).read().rstrip("\n").split("\n")

# ---------------- interpreter ----------------
grid = {}
for y, l in enumerate(lines):
    for x, ch in enumerate(l):
        grid[(x, y)] = ord(ch)
CW, CH = max(80, max(map(len, lines))), max(25, len(lines))
g = lambda x, y: grid.get((x, y), 32)
stdin = list(text.encode())[::-1]
stack, output = [], ""

def pop():
    return stack.pop() if stack else 0

def run():
    """Generator: yields (x, y) before executing each instruction."""
    global output
    x = y = 0; dx, dy = 1, 0; strmode = False
    while True:
        yield x, y
        c = g(x, y); ch = chr(c) if 0 <= c < 128 else "?"
        if strmode:
            if ch == '"': strmode = False
            else: stack.append(c)
        elif ch.isdigit(): stack.append(int(ch))
        elif ch in "+-*/%`":
            b, a = pop(), pop()
            stack.append({"+": a + b, "-": a - b, "*": a * b, "`": int(a > b),
                          "/": int(a / b) if b else 0,
                          "%": (abs(a) % abs(b)) * (1 if a >= 0 else -1) if b else 0}[ch])
        elif ch == "!": stack.append(int(pop() == 0))
        elif ch in "><^v": dx, dy = {">": (1, 0), "<": (-1, 0), "^": (0, -1), "v": (0, 1)}[ch]
        elif ch == "_": dx, dy = (-1 if pop() else 1), 0
        elif ch == "|": dx, dy = 0, (-1 if pop() else 1)
        elif ch == '"': strmode = True
        elif ch == ":": a = pop(); stack.extend([a, a])
        elif ch == "\\": b, a = pop(), pop(); stack.extend([b, a])
        elif ch == "$": pop()
        elif ch == ".": output += f"{pop()} "
        elif ch == ",": output += chr(pop())
        elif ch == "#": x, y = (x + dx) % CW, (y + dy) % CH
        elif ch == "p": yy, xx, v = pop(), pop(), pop(); grid[(xx, yy)] = v
        elif ch == "g": yy, xx = pop(), pop(); stack.append(g(xx, yy))
        elif ch == "~": stack.append(stdin.pop() if stdin else -1)
        elif ch == "@": return
        elif ch != " ": raise SystemExit(f"unknown instruction {ch!r} at {x},{y}")
        x, y = (x + dx) % CW, (y + dy) % CH

total = sum(1 for _ in run())
assert output.strip() == "4268" or inp != "examples-part1/4268.txt", output
# reset for the real (rendered) run
grid.clear()
for y, l in enumerate(lines):
    for x, ch in enumerate(l):
        grid[(x, y)] = ord(ch)
stdin = list(text.encode())[::-1]; stack.clear(); output = ""

# ---------------- frame schedule ----------------
SLOW = 120          # first steps, one frame each
FRAMES = 900
ratio = (total / SLOW) ** (1 / (FRAMES - SLOW))
marks, s = [], 1.0
for k in range(FRAMES):
    s = k + 1 if k < SLOW else s * ratio
    marks.append(min(total, max(int(round(s)), (marks[-1] + 1) if marks else 1)))
marks = sorted(set(marks)); marks[-1] = total

# ---------------- rendering ----------------
font = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 11)
hfont = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 15)
cw, chh = int(round(font.getlength("M"))), 14
codew = max(map(len, lines))
PAD, HEAD = 12, 64
W, H = codew * cw + 2 * PAD, len(lines) * chh + HEAD + PAD
BG, FG, DIM = (24, 26, 35), (150, 160, 175), (90, 98, 112)
TRAIL = [(255, 170, 60), (200, 120, 50), (150, 85, 45), (105, 62, 42)]
CUR, ACC = (255, 230, 80), (120, 200, 255)

base = Image.new("RGB", (W, H), BG)
d0 = ImageDraw.Draw(base)
for y, l in enumerate(lines):
    for x, ch in enumerate(l):
        if ch != " ":
            d0.text((PAD + x * cw, HEAD + y * chh), ch, font=font, fill=FG)

def cell_box(x, y):
    return (PAD + x * cw, HEAD + y * chh, PAD + (x + 1) * cw - 1, HEAD + (y + 1) * chh - 1)

def combo():
    n, code = g(0, 99), g(6, 99)
    if n == 32 or code == 32: return ""
    out = []
    for _ in range(3):
        b = code % (n + 1); code //= n + 1
        if b < n: out.append(labels[b])
    return "".join(out) or "(none)"

frames, durations, seen = [], [], {}
fi = 0
for step, (x, y) in enumerate(run(), 1):
    seen[(x, y)] = fi
    if step != marks[fi]:
        continue
    im = base.copy(); d = ImageDraw.Draw(im)
    for (cx, cy), f in list(seen.items()):
        age = fi - f
        if age >= len(TRAIL): del seen[(cx, cy)]; continue
        if (cx, cy) == (x, y): continue
        d.rectangle(cell_box(cx, cy), fill=TRAIL[age])
        ch = chr(g(cx, cy)); d.text(cell_box(cx, cy)[:2], ch, font=font, fill=BG)
    bx = cell_box(x, y)
    d.rectangle((bx[0] - 4, bx[1] - 4, bx[2] + 4, bx[3] + 4), outline=ACC, width=3)
    d.rectangle(bx, fill=CUR)
    d.text(cell_box(x, y)[:2], chr(g(x, y)), font=font, fill=(0, 0, 0))
    parsing = y < 5
    disp = "-" if parsing or output else g(5, 99)
    total_sum = g(9, 99)
    d.text((PAD, 8), "AoC day 5 part 1 in Befunge  ·  input: " + " ".join(labels), font=hfont, fill=FG)
    d.text((PAD, 34), "display", font=hfont, fill=DIM)
    d.text((PAD + 80, 34), f"{disp}", font=hfont, fill=CUR)
    info = ("parsing the buttons…" if parsing else "done" if output else f"buttons {combo()}")
    d.text((PAD + 200, 34), info, font=hfont, fill=ACC)
    d.text((PAD + 520, 34), f"sum of distinct values {0 if total_sum == 32 else total_sum}", font=hfont, fill=FG)
    d.text((W - PAD - 230, 34), f"step {step:>7,} / {total:,}", font=hfont, fill=DIM)
    if output:
        d.text((W - PAD - 470, 8), f"output: {output.strip()}", font=hfont, fill=CUR)
    frames.append(im.convert("P", palette=Image.ADAPTIVE, colors=32))
    durations.append(4000 if step == total else (90 if fi < SLOW else 40))
    fi += 1
    if fi == len(marks):
        break

frames[0].save(out, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True)
print(f"{len(frames)} frames, {total} steps -> {out}")
