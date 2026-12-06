#!/usr/bin/env python3
"""Assembler: readable mnemonics -> pure Whitespace (space/tab/LF only).

Usage: python3 wsasm.py source.wsa > program.ws

Syntax: one instruction per line, `;` starts a comment, `name:` defines a label.
  push N  dup  copy N  swap  drop  slide N
  add sub mul div mod   store load
  call L  jmp L  jz L  jn L  ret  end
  outc outn readc readn
  .equ NAME N      (constant usable wherever a number is expected)
Macros (expand to plain Whitespace instructions):
  ld X    push X; load               (read variable X)
  st X    push X; swap; store        (pop into variable X)
  incv X  push X; push X; load; push 1; add; store
"""
import sys

S, T, L = " ", "\t", "\n"
SIMPLE = {
    "dup": S + L + S, "swap": S + L + T, "drop": S + L + L,
    "add": T + S + S + S, "sub": T + S + S + T, "mul": T + S + S + L,
    "div": T + S + T + S, "mod": T + S + T + T,
    "store": T + T + S, "load": T + T + T,
    "ret": L + T + L, "end": L + L + L,
    "outc": T + L + S + S, "outn": T + L + S + T,
    "readc": T + L + T + S, "readn": T + L + T + T,
}
NUM = {"push": S + S, "copy": S + T + S, "slide": S + T + L}
LBL = {"call": L + S + T, "jmp": L + S + L, "jz": L + T + S, "jn": L + T + T}


def num(n):
    return (T if n < 0 else S) + format(abs(n), "b").replace("0", S).replace("1", T) + L


def assemble(text):
    consts, labels, lines = {}, {}, []
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.split(";", 1)[0].strip()
        if not line:
            continue
        if line.endswith(":"):
            labels.setdefault(line[:-1], len(labels) + 1)
            lines.append((lineno, "label", line[:-1]))
            continue
        parts = line.split()
        if parts[0] == ".equ":
            consts[parts[1]] = int(parts[2], 0)
            continue
        lines.append((lineno, parts[0], parts[1] if len(parts) > 1 else None))

    def value(tok, lineno):
        if tok in consts:
            return consts[tok]
        try:
            return int(tok, 0)
        except (TypeError, ValueError):
            sys.exit(f"line {lineno}: bad number {tok!r}")

    def label(tok, lineno):
        if tok not in labels:
            sys.exit(f"line {lineno}: unknown label {tok!r}")
        return format(labels[tok], "b").replace("0", S).replace("1", T) + L

    out = []
    for lineno, op, arg in lines:
        if op == "label":
            out.append(L + S + S + label(arg, lineno))
        elif op in SIMPLE:
            out.append(SIMPLE[op])
        elif op in NUM:
            out.append(NUM[op] + num(value(arg, lineno)))
        elif op in LBL:
            out.append(LBL[op] + label(arg, lineno))
        elif op == "ld":        # [] -> [heap[X]]
            out.append(NUM["push"] + num(value(arg, lineno)) + SIMPLE["load"])
        elif op == "st":        # [v] -> []   heap[X] = v
            out.append(NUM["push"] + num(value(arg, lineno)) + SIMPLE["swap"] + SIMPLE["store"])
        elif op == "incv":      # heap[X] += 1
            a = NUM["push"] + num(value(arg, lineno))
            out.append(a + a + SIMPLE["load"] + NUM["push"] + num(1) + SIMPLE["add"] + SIMPLE["store"])
        else:
            sys.exit(f"line {lineno}: unknown op {op!r}")
    return "".join(out)


if __name__ == "__main__":
    with open(sys.argv[1]) as f:
        sys.stdout.write(assemble(f.read()))
