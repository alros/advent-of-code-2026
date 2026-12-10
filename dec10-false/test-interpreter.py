#!/usr/bin/env python3
"""Unit tests for false.py: classic FALSE snippets with known output."""
import io
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from false import run, FalseError  # noqa: E402

CASES = [
    # (program, stdin, expected stdout)
    ('1 2+.', '', '3'),
    ('10 3-. 7 2/. 7_ 2/. 6 7*.', '', '7'+'3'+'-3'+'42'),
    ('5_ .', '', '-5'),
    ("'A,", '', 'A'),
    ('"Hello, World!\n"', '', 'Hello, World!\n'),
    ('1 2 3@...', '', '132'),                       # rot: 1 2 3 -> 2 3 1
    ('1 2\\..', '', '12'),
    ('1 2 3 2ø.', '', '1'),                         # pick: 0 = top
    ('1 2 3 0ø....', '', '3321'),
    ('1 2 3 2O.', '', '1'),                         # ASCII spelling of ø
    ('1 2=. 2 2=. 3 2>. 2 3>.', '', '0-1-10'),
    ('12 10&. 12 10|. 0~.', '', '814-1'),
    ('3 a: a;a;*.', '', '9'),
    ('[1+]f: 4f;!f;!.', '', '6'),
    ('1[2.]? 0[3.]?', '', '2'),
    ('9 1 1=$[\\"t"\\]?~["f"]? 1 2=$[\\"t"\\]?~["f"]?.', '', 'tf9'),   # if-else idiom
    ('1i:[i;6>~][i;.i;1+i:]#', '', '123456'),
    ('[$1=$[\\%1\\]?~[$1-f;!*]?]f: 10f;!.', '', '3628800'),   # recursive factorial
    ('[^$1_=~][,]#', 'cat me', 'cat me'),
    ('^^^...', 'ab', '-19897'),                      # EOF is -1
    ('{comment} 2 {more}3*.', '', '6'),
    ('2 100[$0=~][\\2*\\1-]#%.', '', str(2 ** 101)),  # unbounded integers
    ('[$0=$[\\%0\\]?~[1-f;!]?]f: 100000f;!.', '', '0'),  # deep recursion
]

ERRORS = ['%', '1!', '[', ']', '1 5ø', '1 0/', 'X']


def main():
    fail = 0
    for prog, inp, want in CASES:
        out = io.StringIO()
        try:
            run(prog, io.BytesIO(inp.encode()), out)
            got = out.getvalue()
        except FalseError as e:
            got = f'error: {e}'
        if got != want:
            fail += 1
            print(f'FAIL {prog!r}: got {got!r} want {want!r}')
    for prog in ERRORS:
        try:
            run(prog, io.BytesIO(b''), io.StringIO())
            fail += 1
            print(f'FAIL {prog!r}: expected an error')
        except FalseError:
            pass
    print(f'{len(CASES) + len(ERRORS) - fail} passed, {fail} failed')
    sys.exit(1 if fail else 0)


if __name__ == '__main__':
    main()
