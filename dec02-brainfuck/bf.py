#!/usr/bin/env python3
"""Minimal Brainfuck interpreter: 8-bit wrapping cells, EOF leaves the cell unchanged.

Usage: python3 bf.py solution.bf < input.txt
"""
import sys


def run(code, data):
    code = [c for c in code if c in '+-<>[].,']
    jump, stack = {}, []
    for i, c in enumerate(code):
        if c == '[':
            stack.append(i)
        elif c == ']':
            j = stack.pop()
            jump[i], jump[j] = j, i
    tape, p, ip, inp, out = [0] * 100000, 0, 0, 0, []
    while ip < len(code):
        c = code[ip]
        if c == '+':
            tape[p] = (tape[p] + 1) & 255
        elif c == '-':
            tape[p] = (tape[p] - 1) & 255
        elif c == '>':
            p += 1
        elif c == '<':
            p -= 1
        elif c == '.':
            out.append(chr(tape[p]))
        elif c == ',':
            if inp < len(data):
                tape[p] = data[inp]
                inp += 1
        elif c == '[' and tape[p] == 0:
            ip = jump[ip]
        elif c == ']' and tape[p] != 0:
            ip = jump[ip]
        ip += 1
    return ''.join(out)


if __name__ == '__main__':
    with open(sys.argv[1]) as f:
        sys.stdout.write(run(f.read(), sys.stdin.buffer.read()))
