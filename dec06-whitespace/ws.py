#!/usr/bin/env python3
"""Minimal Whitespace interpreter.

Usage: python3 ws.py program.ws < input

Only space, tab and linefeed are significant; every other byte is a comment.
Unbounded integers, sparse heap (unset cells read as 0).
readc stores -1 at EOF; readn at EOF is an error.
"""
import sys

S, T, L = " ", "\t", "\n"

# (imp+command) -> (name, has_arg, arg_kind)
OPS = {
    S + S: ("push", "num"), S + L + S: ("dup", None), S + T + S: ("copy", "num"),
    S + L + T: ("swap", None), S + L + L: ("drop", None), S + T + L: ("slide", "num"),
    T + S + S + S: ("add", None), T + S + S + T: ("sub", None), T + S + S + L: ("mul", None),
    T + S + T + S: ("div", None), T + S + T + T: ("mod", None),
    T + T + S: ("store", None), T + T + T: ("load", None),
    L + S + S: ("label", "lbl"), L + S + T: ("call", "lbl"), L + S + L: ("jmp", "lbl"),
    L + T + S: ("jz", "lbl"), L + T + T: ("jn", "lbl"), L + T + L: ("ret", None),
    L + L + L: ("end", None),
    T + L + S + S: ("outc", None), T + L + S + T: ("outn", None),
    T + L + T + S: ("readc", None), T + L + T + T: ("readn", None),
}


def parse(src, spans=None):
    """Return (prog, labels).  If `spans` is a list, append (name, start, end)
    for every instruction, as indices into the space/tab/LF-only code."""
    code = "".join(c for c in src if c in " \t\n")
    prog, labels, i = [], {}, 0
    while i < len(code):
        start = i
        for k in (1, 2, 3, 4):
            if code[i:i + k] in OPS:
                name, kind = OPS[code[i:i + k]]
                i += k
                break
        else:
            raise SyntaxError(f"unknown instruction at {i}: {code[i:i+4]!r}")
        arg = None
        if kind:
            j = code.index(L, i)
            bits = code[i:j]
            i = j + 1
            if kind == "num":
                if not bits:
                    raise SyntaxError("number without sign")
                v = int("0" + "".join("1" if b == T else "0" for b in bits[1:]), 2)
                arg = -v if bits[0] == T else v
            else:
                arg = bits
        if name == "label":
            if arg in labels:
                raise SyntaxError(f"duplicate label {arg!r}")
            labels[arg] = len(prog)
        prog.append((name, arg))
        if spans is not None:
            spans.append((name, start, i))
    return prog, labels


def run(prog, labels, inp, out):
    stack, heap, calls, pc = [], {}, [], 0
    steps = 0
    while True:
        if pc >= len(prog):
            raise RuntimeError("fell off the end of the program")
        name, arg = prog[pc]
        pc += 1
        steps += 1
        if name == "push": stack.append(arg)
        elif name == "dup": stack.append(stack[-1])
        elif name == "copy": stack.append(stack[-1 - arg])
        elif name == "swap": stack[-1], stack[-2] = stack[-2], stack[-1]
        elif name == "drop": stack.pop()
        elif name == "slide":
            top = stack.pop()
            if arg: del stack[-arg:]
            stack.append(top)
        elif name in ("add", "sub", "mul", "div", "mod"):
            b, a = stack.pop(), stack.pop()
            if name == "add": stack.append(a + b)
            elif name == "sub": stack.append(a - b)
            elif name == "mul": stack.append(a * b)
            elif name == "div": stack.append(a // b)
            else: stack.append(a % b)
        elif name == "store":
            v, a = stack.pop(), stack.pop()
            heap[a] = v
        elif name == "load": stack.append(heap.get(stack.pop(), 0))
        elif name == "label": pass
        elif name == "call": calls.append(pc); pc = labels[arg]
        elif name == "jmp": pc = labels[arg]
        elif name == "jz":
            if stack.pop() == 0: pc = labels[arg]
        elif name == "jn":
            if stack.pop() < 0: pc = labels[arg]
        elif name == "ret": pc = calls.pop()
        elif name == "end": return steps
        elif name == "outc": out.write(chr(stack.pop()))
        elif name == "outn": out.write(str(stack.pop()))
        elif name == "readc":
            c = inp.read(1)
            heap[stack.pop()] = ord(c) if c else -1
        elif name == "readn":
            line = inp.readline()
            if not line: raise EOFError("readn at EOF")
            heap[stack.pop()] = int(line.strip())


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Whitespace interpreter")
    ap.add_argument("program")
    ap.add_argument("--highlight-to-png", metavar="OUT.png", nargs="?", const="",
                    help="instead of running, draw the program as a PNG "
                         "(spaces light red, tabs light blue, instructions outlined); "
                         "default file: the program name with .png")
    args = ap.parse_args()
    with open(args.program, encoding="latin-1") as f:
        src = f.read()
    if args.highlight_to_png is not None:
        import os
        import wshighlight
        out = args.highlight_to_png or os.path.splitext(args.program)[0] + ".png"
        spans = []
        parse(src, spans)
        wshighlight.render(src, spans, out)
        print(f"wrote {out} ({len(spans)} instructions)", file=sys.stderr)
        return
    prog, labels = parse(src)
    run(prog, labels, sys.stdin, sys.stdout)
    sys.stdout.flush()


if __name__ == "__main__":
    main()
