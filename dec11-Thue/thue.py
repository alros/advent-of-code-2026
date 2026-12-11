#!/usr/bin/env python3
"""A small Thue interpreter (no Thue implementation was installed).

usage: thue.py [-m leftmost|rightmost|random] [-s SEED] [-t] [-n MAXSTEPS] program.t  < input

Language (https://esolangs.org/wiki/Thue):
  * rules `lhs::=rhs`, one per line, until a line whose two sides are empty/whitespace (`::=`);
    other lines before it (no `::=`) are ignored;
  * the rest of the file is the initial state (lines joined, final newline dropped);
  * rhs `:::`  -> the matched text is replaced by one line of stdin (newline stripped; at EOF the
    empty string);
  * rhs `~text` -> the matched text is deleted and `text` is printed, with no newline, except that
    an empty `~` prints a newline (Laurent Vogel's convention, quoted on the wiki);
  * a step applies any rule whose lhs occurs in the state; the program ends when none applies.

Strategies: `random` is the classic semantics (a random applicable rule, a random occurrence);
`leftmost` (default, fast) applies the match that starts leftmost, ties going to the rule listed
first; `rightmost` the match that starts rightmost.  A program meant for Thue must give the same
result under all of them.  The source is read as UTF-8, so symbols may be any characters.
"""
import random

import sys


def parse(src):
    lines = src.split('\n')
    rules = []
    for i, line in enumerate(lines):
        if '::=' not in line:
            continue
        lhs, rhs = line.split('::=', 1)
        if lhs.strip() == '' and rhs.strip() == '':
            init = '\n'.join(lines[i + 1:])
            if init.endswith('\n'):
                init = init[:-1]
            return rules, init
        if lhs == '':
            raise SyntaxError(f'line {i + 1}: empty left-hand side')
        rules.append((lhs, rhs))
    raise SyntaxError('no `::=` line terminating the rule list')


class Machine:
    def __init__(self, rules, inp=sys.stdin, out=sys.stdout):
        self.rules, self.inp, self.out = rules, inp, out

    def apply(self, s, k, pos):
        lhs, rhs = self.rules[k]
        if rhs == ':::':
            line = self.inp.readline()
            rep = line.rstrip('\n').rstrip('\r') if line.endswith('\n') else line
        elif rhs.startswith('~'):
            self.out.write(rhs[1:] if rhs != '~' else '\n')
            rep = ''
        else:
            rep = rhs
        return s[:pos] + rep + s[pos + len(lhs):], len(rep)

    def run(self, s, mode='leftmost', seed=None, trace=False, maxsteps=None):
        steps = 0
        if mode == 'leftmost':
            # rules indexed by their first character, in program order
            index = {}
            for k, (l, _) in enumerate(self.rules):
                index.setdefault(l[0], []).append((k, l))
            back = max(len(l) for l, _ in self.rules) - 1
            start = 0
            while True:
                found = None
                for pos in range(start, len(s)):
                    for k, l in index.get(s[pos], ()):
                        if s.startswith(l, pos):
                            found = k
                            break
                    if found is not None:
                        break
                if found is None:
                    break
                k = found
                if trace:
                    print(f'{steps}: {s}   [{self.rules[k][0]}::={self.rules[k][1]}]', file=sys.stderr)
                s, _ = self.apply(s, k, pos)
                start = max(0, pos - back)
                steps += 1
                if maxsteps and steps >= maxsteps:
                    raise RuntimeError('step limit reached')
        else:
            rnd = random.Random(seed)
            while True:
                cand = [k for k, (l, _) in enumerate(self.rules) if l in s]
                if not cand:
                    break
                if mode == 'random':
                    k = rnd.choice(cand)
                    lhs = self.rules[k][0]
                    occ = [i for i in range(len(s) - len(lhs) + 1) if s.startswith(lhs, i)]
                    pos = rnd.choice(occ)
                else:  # rightmost
                    k, pos = max(((k, s.rfind(self.rules[k][0])) for k in cand), key=lambda t: (t[1], -t[0]))
                if trace:
                    print(f'{steps}: {s}   [{self.rules[k][0]}::={self.rules[k][1]}]', file=sys.stderr)
                s, _ = self.apply(s, k, pos)
                steps += 1
                if maxsteps and steps >= maxsteps:
                    raise RuntimeError('step limit reached')
        self.out.flush()
        return s, steps


def main(argv):
    mode, seed, trace, maxsteps, args = 'leftmost', None, False, None, []
    it = iter(argv)
    for a in it:
        if a == '-m':
            mode = next(it)
        elif a == '-s':
            seed = int(next(it))
        elif a == '-t':
            trace = True
        elif a == '-n':
            maxsteps = int(next(it))
        else:
            args.append(a)
    if len(args) != 1 or mode not in ('leftmost', 'rightmost', 'random'):
        sys.exit(__doc__)
    with open(args[0], encoding='utf-8') as f:
        rules, init = parse(f.read())
    sys.stdin.reconfigure(encoding='utf-8')
    sys.stdout.reconfigure(encoding='utf-8')
    final, steps = Machine(rules).run(init, mode, seed, trace, maxsteps)
    if trace:
        print(f'halted after {steps} steps, final state {final!r}', file=sys.stderr)


if __name__ == '__main__':
    main(sys.argv[1:])
