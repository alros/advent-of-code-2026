#!/usr/bin/env python3
"""Pours the tokens of a C file without preprocessor lines into a Christmas tree.

usage: shape.py compact-part1.c > solution-part1.c

The tokens keep their order; two tokens touch unless gluing them would lex differently
(`a b`, `- -`, `/ *`...).  Rows shorter than the outline are padded with spaces between tokens
or, when there is room, with ornament comments like /*~o~*/.  The tree grows (more rows per tier)
until all the tokens fit; what is left of the outline gets only ornaments."""
import re
import sys

TOK = re.compile(r'''/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[A-Za-z_0-9]+|'''
                 r'''\.\.\.|>>=|<<=|\+\+|--|->|<=|>=|==|!=|&&|\|\||[-+*/%&|^]=|<<|>>|\S''', re.S)
ORN = 'o*+@o$*%'


def lex(s):
    return [t for t in TOK.findall(s) if not t.startswith(('/*', '//'))]


def sep(a, b):
    """'' if the two tokens can touch, else ' '"""
    return '' if TOK.findall(a + b) == [a, b] else ' '


def render(row):
    text = row[0] if row else ''
    for x, y in zip(row, row[1:]):
        text += sep(x, y) + y
    return text


def ornament(k, i):
    """a comment of exactly k >= 4 characters"""
    return '/*' + ''.join(ORN[(i + j) % len(ORN)] if (i + j) % 3 == 1 else '~'
                          for j in range(k - 4)) + '*/'


def pad(row, w, n):
    """row of tokens -> exactly w characters (or more, if a single token is wider)"""
    text = render(row)
    gap = w - len(text)
    if gap <= 0:
        return text
    if not row:
        return ornament(max(gap, 4), n)
    if gap < 4 or (gap < 7 and len(row) > 6):
        if len(row) == 1:
            return text
        seps = [sep(x, y) for x, y in zip(row, row[1:])]
        for j in range(gap):
            seps[(j * 7 + n) % len(seps)] += ' '
        return row[0] + ''.join(s + t for s, t in zip(seps, row[1:]))
    if gap >= 10:   # ornaments on both sides
        left = gap // 2 - 1
        return ornament(left, n) + ' ' + text + ' ' + ornament(gap - left - 2, n + 5)
    if gap >= 5 or text.endswith('/'):
        return text + ' ' + ornament(gap - 1, n)
    return text + ornament(gap, n)


def fill(tokens, widths):
    out, i = [], 0
    for n, w in enumerate(widths):
        row, length = [], 0
        while i < len(tokens):
            t = tokens[i]
            new = length + len(t) + (len(sep(row[-1], t)) if row else 0)
            if new > w and row:
                break
            row.append(t)
            length = new
            i += 1
        out.append(pad(row, w, n))
    return out, i


def outline(r, x, trunk):
    """4 tiers of r, r+2, r+4, r+6 rows, x extra columns on every row, then the trunk"""
    widths = []
    for t in range(4):
        start = 6 + 14 * t + x
        widths += [start + 4 * i for i in range(r + 2 * t)]
    return widths + [12 + x // 2 * 2] * trunk


def main():
    tokens = lex(open(sys.argv[1]).read())
    # the smallest outline whose last trunk row (3 to 7 rows) still holds code
    best = None
    for r in range(3, 30):
        for x in range(0, 14, 2):
            for trunk in range(3, 8):
                widths = outline(r, x, trunk)
                rows, used = fill(tokens, widths)
                last = fill(tokens, widths[:-1])[1]
                if used == len(tokens) and last < len(tokens) and (
                        best is None or sum(widths) < sum(best[0])):
                    best = widths, rows
    widths, rows = best
    star = ['/*\\|/*/', '/*-(*)-*/', '/*/|\\*/']
    pot = ['/*' + '=' * 22 + '*/', '/*\\  MERRY  XMAS  /*/', '/*' + '_' * 16 + '*/']
    width = max(widths)
    for ln in star + rows + pot:
        print((' ' * ((width - len(ln)) // 2) + ln).rstrip())


if __name__ == '__main__':
    main()
