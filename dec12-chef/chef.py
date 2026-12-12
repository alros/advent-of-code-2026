#!/usr/bin/env python3
"""chef.py — a reference interpreter for Chef, written independently of chef.c with the same
choices where the specification is silent (see the header of chef.c): integers, truncating
Divide, Take reads whitespace-separated integers (0 at end of input), dry values printed as
numbers with no separator, liquid values as characters, an auxiliary recipe's first bowl pushed
bottom first onto the caller's first bowl.  Slow: meant for small runs and for cross-checking.

usage: chef.py recipe.chef < numbers"""
import random
import re
import sys

DRY = {'g', 'kg', 'pinch', 'pinches'}
LIQ = {'ml', 'l', 'dash', 'dashes'}
ANY = {'cup', 'cups', 'teaspoon', 'teaspoons', 'tablespoon', 'tablespoons'}
BOWL = r'(?:the )?(?:(\d+)(?:st|nd|rd|th) )?mixing bowl'
DISH = r'(?:the )?(?:(\d+)(?:st|nd|rd|th) )?baking dish'


class ChefError(Exception):
    pass


def idx(m):
    return int(m) - 1 if m else 0


def parse_ingredient(line):
    p = line.strip()
    value, dry, liq = None, False, False
    m = re.match(r'(-?\d+)\s+(.*)', p)
    if m:
        value, p = int(m.group(1)), m.group(2)
    m = re.match(r'(heaped|level)\s+(.*)', p)
    if m:
        dry, p = True, m.group(2)
    parts = p.split(None, 1)
    if len(parts) == 2 and parts[0] in DRY | LIQ | ANY:
        dry = dry or parts[0] in DRY
        liq = parts[0] in LIQ
        p = parts[1]
    return p.strip(), value, dry, liq


def parse_stmt(s, names):
    def ing(n):
        n = n.strip()
        if n not in names:
            raise ChefError('unknown ingredient: ' + n)
        return n
    pats = [
        (r'Take (.+) from refrigerator', lambda m: ('take', ing(m[1]))),
        (r'Put (.+) into ' + BOWL, lambda m: ('put', ing(m[1]), idx(m[2]))),
        (r'Fold (.+) into ' + BOWL, lambda m: ('fold', ing(m[1]), idx(m[2]))),
        (r'Add dry ingredients(?: to ' + BOWL + ')?', lambda m: ('adddry', idx(m[1]))),
        (r'Add (.+?)(?: to ' + BOWL + ')?', lambda m: ('add', ing(m[1]), idx(m[2]))),
        (r'Remove (.+?)(?: from ' + BOWL + ')?', lambda m: ('remove', ing(m[1]), idx(m[2]))),
        (r'Combine (.+?)(?: into ' + BOWL + ')?', lambda m: ('combine', ing(m[1]), idx(m[2]))),
        (r'Divide (.+?)(?: into ' + BOWL + ')?', lambda m: ('divide', ing(m[1]), idx(m[2]))),
        (r'Liqu[ei]fy contents of ' + BOWL, lambda m: ('liqbowl', idx(m[1]))),
        (r'Liqu[ei]fy (.+)', lambda m: ('liq', ing(m[1]))),
        (r'Stir(?: ' + BOWL + r')? for (\d+) minutes', lambda m: ('stir', idx(m[1]), int(m[2]))),
        (r'Stir (.+) into ' + BOWL, lambda m: ('stiring', ing(m[1]), idx(m[2]))),
        (r'Mix(?: ' + BOWL + ')? well', lambda m: ('mix', idx(m[1]))),
        (r'Clean ' + BOWL, lambda m: ('clean', idx(m[1]))),
        (r'Pour contents of ' + BOWL + ' into ' + DISH, lambda m: ('pour', idx(m[1]), idx(m[2]))),
        (r'Set aside', lambda m: ('setaside',)),
        (r'Serve with (.+)', lambda m: ('serve', m[1].strip())),
        (r'Refrigerate(?: for (\d+) hours?)?', lambda m: ('refrig', int(m[1] or 0))),
        (r'(\S+)(?: the (.+))? until (\S+)', lambda m: ('end', m[1], ing(m[2]) if m[2] else None, m[3])),
        (r'(\S+) the (.+)', lambda m: ('loop', m[1], ing(m[2]))),
    ]
    for pat, f in pats:
        m = re.fullmatch(pat, s)
        if m:
            return f(m)
    raise ChefError('cannot parse statement: ' + s)


def parse(text):
    paras = [p.strip() for p in re.split(r'\n[ \t\r]*\n', text.replace('\r', '')) if p.strip()]
    recipes, i = {}, 0
    order = []
    while i < len(paras):
        title = paras[i].split('\n')[0].strip().rstrip('.').strip()
        i += 1
        ings = {}
        while i < len(paras) and not paras[i].startswith(('Ingredients.', 'Method.')):
            i += 1
        if i < len(paras) and paras[i].startswith('Ingredients.'):
            for line in paras[i][len('Ingredients.'):].split('\n'):
                if line.strip():
                    n, v, d, l = parse_ingredient(line)
                    ings[n] = (v, d, l)
            i += 1
        while i < len(paras) and paras[i].startswith(('Cooking time', 'Pre-heat')):
            i += 1
        if i >= len(paras) or not paras[i].startswith('Method.'):
            raise ChefError('missing Method in ' + title)
        body = ' '.join(paras[i][len('Method.'):].split())
        i += 1
        stmts, stack = [], []
        for s in body.split('.'):
            s = s.strip()
            if not s:
                continue
            st = list(parse_stmt(s, ings))
            if st[0] == 'loop':
                stack.append(len(stmts))
                st.append(None)
            elif st[0] == 'end':
                if not stack:
                    raise ChefError('until without loop: ' + s)
                start = stack.pop()
                verb = stmts[start][1].lower()
                stem = verb[:-1] if len(verb) > 1 and verb.endswith('e') else verb
                if not st[3].lower().startswith(stem):
                    raise ChefError('loop verbs do not match: ' + s)
                st.append(start)
                stmts[start][3] = len(stmts)
            stmts.append(st)
        if stack:
            raise ChefError('unterminated loop in ' + title)
        serves = 0
        if i < len(paras) and paras[i].startswith('Serves '):
            serves = int(re.match(r'Serves (\d+)', paras[i])[1])
            i += 1
        recipes[title.lower()] = (ings, stmts, serves)
        order.append(title.lower())
    return recipes, order


class Machine:
    def __init__(self, recipes, inp, out):
        self.recipes, self.inp, self.out = recipes, inp, out

    def take(self):
        return next(self.inp, 0)

    def serve(self, dishes, k):
        for d in dishes[:k]:
            while d:
                v, liq = d.pop()
                self.out.write(chr(v) if liq else str(v))

    def run(self, name, bowls, dishes, main=False):
        ings_decl, stmts, serves = self.recipes[name]
        ing = {n: [v, l, d] for n, (v, d, l) in ings_decl.items()}   # value, liquid, dry

        def bowl(k):
            while len(bowls) <= k:
                bowls.append([])
            return bowls[k]

        def val(n):
            if ing[n][0] is None:
                raise ChefError('undefined ingredient: ' + n)
            return ing[n][0]
        pc = 0
        while pc < len(stmts):
            st = stmts[pc]
            op = st[0]
            if op == 'take':
                ing[st[1]][0] = self.take()
            elif op == 'put':
                bowl(st[2]).append((val(st[1]), ing[st[1]][1]))
            elif op == 'fold':
                b = bowl(st[2])
                if not b:
                    raise ChefError('Fold from an empty mixing bowl')
                v, l = b.pop()
                ing[st[1]][0], ing[st[1]][1] = v, l
            elif op in ('add', 'remove', 'combine', 'divide'):
                b = bowl(st[2])
                if not b:
                    raise ChefError('arithmetic on an empty mixing bowl')
                x, l = b[-1]
                y = val(st[1])
                if op == 'add':
                    x += y
                elif op == 'remove':
                    x -= y
                elif op == 'combine':
                    x *= y
                else:
                    if y == 0:
                        raise ChefError('division by zero')
                    q = abs(x) // abs(y)
                    x = q if (x >= 0) == (y > 0) else -q
                b[-1] = (x, l)
            elif op == 'adddry':
                bowl(st[1]).append((sum(v[0] for v in ing.values() if v[2] and v[0] is not None), False))
            elif op == 'liq':
                ing[st[1]][1] = True
            elif op == 'liqbowl':
                b = bowl(st[1])
                b[:] = [(v, True) for v, _ in b]
            elif op in ('stir', 'stiring'):
                b = bowl(st[1] if op == 'stir' else st[2])
                k = st[2] if op == 'stir' else val(st[1])
                if b and k > 0:
                    k = min(k, len(b) - 1)
                    top = b.pop()
                    b.insert(len(b) - k, top)
            elif op == 'mix':
                random.shuffle(bowl(st[1]))
            elif op == 'clean':
                bowl(st[1]).clear()
            elif op == 'pour':
                while len(dishes) <= st[2]:
                    dishes.append([])
                dishes[st[2]].extend(bowl(st[1]))
            elif op == 'loop':
                if val(st[2]) == 0:
                    pc = st[3]
            elif op == 'end':
                if st[2]:
                    ing[st[2]][0] = val(st[2]) - 1
                pc = st[4] - 1
            elif op == 'setaside':
                depth, k = 0, pc + 1
                while k < len(stmts):
                    if stmts[k][0] == 'loop':
                        depth += 1
                    elif stmts[k][0] == 'end':
                        if depth == 0:
                            break
                        depth -= 1
                    k += 1
                pc = k
            elif op == 'serve':
                cb = [list(b) for b in bowls]
                cd = [list(d) for d in dishes]
                self.run(st[1].lower(), cb, cd)
                bowl(0).extend(cb[0] if cb else [])
            elif op == 'refrig':
                if st[1]:
                    self.serve(dishes, st[1])
                return
            pc += 1
        if main and serves:
            self.serve(dishes, serves)


def main():
    recipes, order = parse(open(sys.argv[1]).read())
    nums = (int(x) for x in sys.stdin.read().split())
    sys.setrecursionlimit(10000)
    Machine(recipes, nums, sys.stdout).run(order[0], [], [], main=True)


if __name__ == '__main__':
    main()
