#!/usr/bin/env python3
"""Unit tests for thue.py: parsing, output/input conventions, strategies, classic programs."""
import io
import sys
import unittest

sys.path.insert(0, __import__('os').path.dirname(__file__))
import thue  # noqa: E402


def run(src, inp='', mode='leftmost', seed=0):
    rules, init = thue.parse(src)
    out = io.StringIO()
    final, steps = thue.Machine(rules, io.StringIO(inp), out).run(init, mode, seed)
    return out.getvalue(), final


class TestThue(unittest.TestCase):
    def test_parse(self):
        rules, init = thue.parse('a::=b\nnot a rule\n x ::= y \n  ::=  \nab\ncd\n')
        self.assertEqual(rules, [('a', 'b'), (' x ', ' y ')])
        self.assertEqual(init, 'ab\ncd')
        with self.assertRaises(SyntaxError):
            thue.parse('a::=b\n')
        with self.assertRaises(SyntaxError):
            thue.parse('::=b\n::=\nx')

    def test_rewrite_until_stuck(self):
        self.assertEqual(run('ab::=ba\n::=\naabb')[1], 'bbaa')

    def test_output(self):
        self.assertEqual(run('a::=~Hello\nb::=~\n::=\nab'), ('Hello\n', ''))

    def test_input(self):
        self.assertEqual(run('x::=:::\n::=\n[x][x][x]', 'one\r\ntwo\n')[1], '[one][two][]')
        self.assertEqual(run('x::=:::\n::=\n[x]', 'last')[1], '[last]')

    def test_binary_increment_all_strategies(self):
        # classic esolangs-style example: increment a binary number between underscores
        src = '1_::=1++\n0_::=1\n01++::=10\n11++::=1++0\n_0++::=_10\n_1++::=_10\n::=\n_1011_'
        for mode in ('leftmost', 'rightmost', 'random'):
            self.assertEqual(run(src, mode=mode)[1], '_1100', mode)

    def test_leftmost_tie_goes_to_first_rule(self):
        self.assertEqual(run('ab::=X\na::=Y\n::=\nab')[1], 'X')
        self.assertEqual(run('a::=Y\nab::=X\n::=\nab')[1], 'Yb')

    def test_rightmost(self):
        self.assertEqual(run('a::=~L\nb::=~R\n::=\nab', mode='rightmost')[0], 'RL')

    def test_random_is_seeded(self):
        src = 'S::=~a\nS::=~b\n::=\nSSSSSSSSSS'
        self.assertEqual(run(src, mode='random', seed=1), run(src, mode='random', seed=1))
        outs = {run(src, mode='random', seed=s)[0] for s in range(5)}
        self.assertGreater(len(outs), 1)


if __name__ == '__main__':
    unittest.main()
