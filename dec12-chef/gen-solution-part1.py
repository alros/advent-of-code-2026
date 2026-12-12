#!/usr/bin/env python3
"""Generates solution-part1.chef, a Chef recipe for a Christmas feast that solves day 12 part 1.

usage: gen-solution-part1.py > solution-part1.chef

The recipe reads numbers (see solution-part1.sh): K, then the bytes of the input, then 0.

Algorithm (same idea as ../dec12-c, restricted to the middle openings of every block, which is
what the C solution finds on the example and on the real input): every block is summarised by
the 6 distances between the middle cells of its four sides (N, E, S, W).  Level 0 summarises the
wall maps (each cell is a block: open = all distances 0, wall = all infinite); each next level
summarises every room's letter map from the summaries of the level below; the answer is the W-E
distance of room T (the first room if there is none) after K levels.

Summarising a grid of blocks ("Roast Turkey", the auxiliary recipe) is a shortest path from the
N, E and S middle ports: labels for the 4 ports of every block, relaxed by sweeps over the grid,
alternately backwards and forwards, until nothing changes.  A sweep pops the label records of
one mixing bowl and pushes them on another, which reverses the order for the next sweep; the
labels of the row above (or below) wait in a queue: a bowl whose top is the oldest value, a new
value being pushed and stirred to the bottom.  Comparisons: d = a - b, (d + 10^18) / 10^18 is
1 when a >= b and 0 otherwise.
"""
import sys

INF = 10 ** 17
BIG = 10 ** 18

NAMES = '''turkey|goose|roast ham|duck|chestnuts|cranberries|brussels sprouts|parsnips|carrots|
potatoes|red cabbage|chipolatas|pigs in blankets|sage|onions|thyme|rosemary|bay leaves|cloves|
cinnamon|nutmeg|ginger|allspice|star anise|orange zest|lemon zest|raisins|sultanas|currants|
candied peel|almonds|walnuts|hazelnuts|pecans|marzipan|icing sugar|brown sugar|caster sugar|
butter|suet|breadcrumbs|eggs|double cream|brandy butter|custard|mince pies|gingerbread|stollen|
panettone|yule log|cocoa|dark chocolate|white chocolate|honey|maple syrup|treacle|port|sherry|
brandy|cider|eggnog|mustard|horseradish|bread sauce|gravy|stuffing|sausage meat|apricots|figs|
dates|prunes|cherries|clementines|satsumas|pomegranate seeds|salt|black pepper|flour|oats|
cornflour|yeast|vanilla|peppermint|candy canes|stilton|crackers|oatcakes|cranberry jelly|
quince paste|smoked salmon|prawns|lobster|oysters|caviar|blinis|sour cream|chives|dill|parsley|
mint|leeks|celery|swede|turnips|beetroot|kale|spinach|mushrooms|truffle|shallots|garlic|
redcurrants|blackberries|blueberries|raspberries|strawberries|kumquats|lychees|mango|pineapple|
coconut|pistachios|cashews|brazil nuts|macadamias|peanuts|toffee|fudge|nougat|marshmallows|
meringue|sponge|jelly|trifle|shortbread|biscotti|florentines|macarons|truffles|pralines'''
NAMES = [n.strip() for n in NAMES.replace('\n', '').split('|')]
VERBS = ['Roast', 'Baste', 'Glaze', 'Stuff', 'Whisk', 'Knead', 'Simmer', 'Sprinkle', 'Peel',
         'Carve', 'Garnish', 'Season', 'Toast', 'Grate', 'Marinate', 'Steam', 'Wrap', 'Decorate',
         'Chill', 'Warm', 'Brown', 'Crumble', 'Infuse', 'Soak', 'Drain', 'Trim', 'Score', 'Taste',
         'Pluck', 'Truss', 'Flake', 'Zest', 'Mash', 'Blanch', 'Poach', 'Sear', 'Melt', 'Dust']
MEASURES = ['g', 'kg', 'pinches', 'heaped tablespoons', 'g', 'level teaspoons', 'kg', 'heaped cups']
PAST = {'Wrap': 'wrapped', 'Trim': 'trimmed', 'Mash': 'mashed', 'Zest': 'zested'}


def past(v):
    return PAST.get(v, v.lower() + ('d' if v.endswith('e') else 'ed'))


class Recipe:
    def __init__(self, title, comment, serves=None, time='', oven=''):
        self.title, self.comment, self.serves = title, comment, serves
        self.time, self.oven = time, oven
        self.vars, self.decl, self.lines = {}, [], []
        self.depth, self.nverb = 0, 0
        self.names = iter(NAMES)

    # ---- ingredients
    def v(self, key, value=0, measure='g'):
        if isinstance(key, str) and key in self.vars.values():
            return key                   # already an ingredient name
        if key not in self.vars:
            name = next(self.names)
            self.vars[key] = name
            if measure == 'g':            # every measure here is dry: values print as numbers
                measure = MEASURES[len(self.decl) % len(MEASURES)]
            self.decl.append(f'{value} {measure} {name}' if measure else f'{value} {name}')
        return self.vars[key]

    def const(self, value):
        return self.v(('const', value), value)

    # ---- statements
    def emit(self, s):
        self.lines.append(s)

    def put(self, x, b):
        self.emit(f'Put {self.v(x)} into the {b} mixing bowl.')

    def fold(self, x, b):
        self.emit(f'Fold {self.v(x)} into the {b} mixing bowl.')

    def op(self, verb, x, b):
        prep = {'Add': 'to', 'Remove': 'from', 'Combine': 'into', 'Divide': 'into'}[verb]
        self.emit(f'{verb} {self.v(x)} {prep} the {b} mixing bowl.')

    def clean(self, b):
        self.emit(f'Clean the {b} mixing bowl.')

    def stir(self, x, b):
        self.emit(f'Stir {self.v(x)} into the {b} mixing bowl.')

    def loop(self, x, body, dec=False):
        verb = VERBS[self.nverb % len(VERBS)]
        self.nverb += 1
        self.emit(f'{verb} the {self.v(x)}.')
        body()
        end = VERBS[(self.nverb + 7) % len(VERBS)]
        if dec:
            self.emit(f'{end} the {self.v(x)} until {past(verb)}.')
        else:
            self.emit(f'{end} until {past(verb)}.')

    def set_aside(self):
        self.emit('Set aside.')

    # ---- macros (scratch: the 9th mixing bowl)
    def let(self, dst, a, *ops):
        """dst = a (op b)...   ops: ('Add', x), ('Remove', x), ('Combine', x), ('Divide', x)"""
        self.put(a, '9th')
        for o, x in ops:
            self.op(o, x, '9th')
        self.fold(dst, '9th')

    def setc(self, dst, value):
        self.let(dst, self.const(value) if not isinstance(value, str) else value)

    def times(self, count, body, key=None):
        """run body count times (count: variable or int); uses a fresh counter"""
        key = key or ('ctr', len(self.lines))
        if isinstance(count, int):
            self.setc(key, count)
        else:
            self.let(key, count)
        self.loop(key, body, dec=True)
        return key

    def if_nonzero(self, x, body):
        def b():
            body()
            self.set_aside()
        self.loop(x, b)

    def if_zero(self, x, body):
        f = ('flag', len(self.lines))
        self.setc(f, 1)
        self.if_nonzero(x, lambda: self.setc(f, 0))
        self.if_nonzero(f, body)

    def if_eq(self, a, b, body):
        d = ('eqd', len(self.lines))
        self.let(d, a, ('Remove', b))
        self.if_zero(d, body)

    def min_into(self, x, c):
        """x = min(x, c)"""
        self.let('d', x, ('Remove', c))
        self.let('s', 'd', ('Add', self.const(BIG)), ('Divide', self.const(BIG)))
        self.let('t', 'd', ('Combine', 's'))
        self.let(x, x, ('Remove', 't'))

    def relax(self, x, y, w):
        """x = min(x, y + w)"""
        self.let('c', y, ('Add', w))
        self.min_into(x, 'c')

    def move(self, src, dst, count, via=None):
        """pop count values from bowl src and push them on bowl dst (reverses them)"""
        self.times(count, lambda: (self.fold('mv', src), self.put('mv', dst)))

    def text(self):
        out = [f'{self.title}.', '', self.comment, '', 'Ingredients.']
        out += self.decl
        if self.time:
            out += ['', f'Cooking time: {self.time}.']
        if self.oven:
            out += ['', f'Pre-heat oven to {self.oven} degrees Celsius.']
        out += ['', 'Method.']
        out += self.lines
        if self.serves:
            out += ['', f'Serves {self.serves}.']
        return '\n'.join(out)


# ======================================================================== the auxiliary recipe
def roast_turkey():
    r = Recipe('Roast Turkey', '''\
The heart of the feast: given the 4th mixing bowl (the guest number and the size of the table),
the 2nd (every table plan) and the 3rd (six spices for every guest), it carves the table of that
guest into blocks and works out how far apart its four doors are. Six numbers come out of the
1st mixing bowl. The 6th and 7th bowls keep the spices of every block, the 8th and 10th the
labels, the 11th is the queue of the row next door, the 9th is for quick sums.''',
               time='3 hours', oven='200')
    one, inf = r.const(1), r.const(INF)
    r.clean('1st')
    r.fold('c', '4th')
    r.fold('n', '4th')
    r.let('h', 'n', ('Divide', r.const(2)))
    r.let('nn', 'n', ('Combine', 'n'))
    r.let('nm1', 'n', ('Remove', one))
    # skip the grids of the rooms before c
    r.let('skip', 'c', ('Combine', 'nn'))
    r.loop('skip', lambda: r.fold('junk', '2nd'), dec=True)
    # weights of every block, raster order (the 6th bowl ends with the last block on top)
    def weights():
        r.fold('ty', '2nd')
        r.let('dig', 'ty', ('Combine', r.const(6)))
        r.let('dig2', 'dig')
        r.loop('dig', lambda: (r.fold('z', '3rd'), r.put('z', '5th')), dec=True)
        for w in ('wNE', 'wNS', 'wNW', 'wES', 'wEW', 'wSW'):
            r.fold(w, '3rd')
        for w in ('wSW', 'wEW', 'wES', 'wNW', 'wNS', 'wNE'):
            r.put(w, '3rd')
        r.loop('dig2', lambda: (r.fold('z', '5th'), r.put('z', '3rd')), dec=True)
        for w in ('wNE', 'wNS', 'wNW', 'wES', 'wEW', 'wSW'):
            r.put(w, '6th')
    r.times('nn', weights)

    # ---- one block of a sweep
    def block(fwd):
        src_l, dst_l, src_w, dst_w = ('10th', '8th', '7th', '6th') if fwd else ('8th', '10th', '6th', '7th')
        for x in ('W', 'S', 'E', 'N'):
            r.fold(x, src_l)
        for w in ('wSW', 'wEW', 'wES', 'wNW', 'wNS', 'wNE'):
            r.fold(w, src_w)
        r.fold('nb', '11th')
        r.let('osum', 'N', ('Add', 'E'), ('Add', 'S'), ('Add', 'W'))
        if fwd:
            r.relax('N', 'nb', one)
            r.relax('W', 'prev', one)
        else:
            r.relax('S', 'nb', one)
            r.relax('E', 'prev', one)
        for x in 'NESW':
            r.let('o' + x, x)
        w = {frozenset('NE'): 'wNE', frozenset('NS'): 'wNS', frozenset('NW'): 'wNW',
             frozenset('ES'): 'wES', frozenset('EW'): 'wEW', frozenset('SW'): 'wSW'}
        for q in 'NESW':
            for p in 'NESW':
                if p != q:
                    r.relax(q, 'o' + p, w[frozenset(p + q)])
        if fwd:
            r.let('prev', 'E')
            r.put('S', '11th')
        else:
            r.let('prev', 'W')
            r.put('N', '11th')
        r.stir('nm1', '11th')
        r.let('osum', 'osum', ('Remove', 'N'), ('Remove', 'E'), ('Remove', 'S'), ('Remove', 'W'))
        r.let('chg', 'chg', ('Add', 'osum'))
        for x in 'NESW':
            r.put(x, dst_l)
        for w_ in ('wNE', 'wNS', 'wNW', 'wES', 'wEW', 'wSW'):
            r.put(w_, dst_w)

    def sweep(fwd):
        r.clean('11th')
        r.times('n', lambda: r.put(inf, '11th'))
        def row():
            r.setc('prev', INF)
            r.times('n', lambda: block(fwd))
        r.times('n', row)

    def source():
        r.let('src', r.const(3), ('Remove', 'srcs'))
        for f, k in (('fN', 0), ('fE', 1), ('fS', 2)):
            r.setc(f, 0)
            r.if_eq('src', r.const(k), lambda f=f: r.setc(f, 1))
        # source block: N (0,h) / E (h,n-1) / S (n-1,h)
        r.let('bN', 'h')
        r.let('bE', 'h', ('Combine', 'n'), ('Add', 'nm1'))
        r.let('bS', 'nm1', ('Combine', 'n'), ('Add', 'h'))
        r.let('bW', 'h', ('Combine', 'n'))
        r.let('t1', 'fN', ('Combine', 'bN'))
        r.let('t2', 'fE', ('Combine', 'bE'))
        r.let('sb', 'fS', ('Combine', 'bS'), ('Add', 't1'), ('Add', 't2'))
        # labels: all infinite but the source port, raster order
        r.clean('8th')
        def init():
            r.let('b', 'nn', ('Remove', 'k'))
            r.setc('isrc', 0)
            r.if_eq('b', 'sb', lambda: r.setc('isrc', 1))
            for x, f in (('N', 'fN'), ('E', 'fE'), ('S', 'fS')):
                r.let('q', 'isrc', ('Combine', f), ('Combine', inf))
                r.let(x, inf, ('Remove', 'q'))
            r.setc('W', INF)
            for x in 'NESW':
                r.put(x, '8th')
        r.times('nn', init, key='k')
        # sweep until nothing changes
        r.setc('more', 1)
        def rounds():
            r.setc('chg', 0)
            sweep(False)
            sweep(True)
            r.let('more', 'chg')
        r.loop('more', rounds)
        # read the four big doors (the 8th bowl has the last block on top)
        def scan():
            r.let('b', 'k2', ('Remove', one))
            for x in ('W', 'S', 'E', 'N'):
                r.fold(x, '8th')
            for x in 'NESW':
                r.if_eq('b', 'b' + x, lambda x=x: r.let('r' + x, x))
        r.times('nn', scan, key='k2')
        r.if_nonzero('fN', lambda: [r.put('r' + x, '1st') for x in 'ESW'])
        r.if_nonzero('fE', lambda: [r.put('r' + x, '1st') for x in 'SW'])
        r.if_nonzero('fS', lambda: r.put('rW', '1st'))
    r.setc('srcs', 3)
    r.loop('srcs', source, dec=True)
    r.emit('Refrigerate.')
    return r


# ======================================================================== the main recipe
def christmas_feast():
    r = Recipe('Christmas Feast', '''\
A feast for the 12th day of Advent. The guests (rooms) arrive one by one from the
refrigerator, each with a table plan and a floor plan; the turkey is roasted nine times over,
every roast built from the one before, and the distance from the west door to the east door of
the guest T is served. Bring the number of roasts and the letters of the invitation to the
kitchen as numbers (solution-part1.sh does it). Mixing bowls: the 1st collects the roasts, the
2nd and 17th the table plans, the 3rd the spices, the 4th the order for the turkey, the 13th the
line being read, the 14th the guests, the 15th the seating chart, the 12th, 16th and 18th are
for moving things around, the 9th is for quick sums.''', serves=1, time='9 hours', oven='180')
    one = r.const(1)
    r.emit('Take guests from refrigerator.')
    r.vars['guests'] = 'guests'          # declared by hand below
    r.decl.append('9 guests')
    # ---- read the invitation: one line at a time into the 13th bowl
    r.setc('reading', 1)
    def char():
        r.emit(f'Take {r.v("ch")} from refrigerator.')
        r.if_zero('ch', lambda: r.setc('reading', 0))
        r.setc('isnl', 0)
        r.if_eq('ch', r.const(10), lambda: r.setc('isnl', 1))
        r.if_zero('ch', lambda: r.setc('isnl', 1))      # the end ends the last line too
        r.setc('other', 1)
        r.if_eq('ch', r.const(10), lambda: r.setc('other', 0))
        r.if_eq('ch', r.const(13), lambda: r.setc('other', 0))
        r.if_zero('ch', lambda: r.setc('other', 0))
        def keep():
            r.put('ch', '13th')
            r.let('len', 'len', ('Add', one))
            r.if_eq('quote', r.const(1), lambda: (r.let('letter', 'ch'), r.setc('quote', 2)))
            r.if_eq('ch', r.const(34), lambda: r.if_zero('quote', lambda: r.setc('quote', 1)))
        r.if_nonzero('other', keep)

        def eol():
            def header():
                r.let('rooms', 'rooms', ('Add', one))
                r.put('letter', '14th')
                r.setc('block', 0)
                r.setc('inblock', 0)
                r.setc('len', 0)
                r.setc('quote', 0)
                r.clean('13th')
            r.if_nonzero('quote', header)
            r.if_zero('len', lambda: r.setc('inblock', 0))

            def row():
                r.if_zero('inblock', lambda: (r.setc('inblock', 1), r.let('block', 'block', ('Add', one))))
                r.move('13th', '12th', 'len')
                def first():
                    r.let('n', 'len')
                    r.move('12th', '16th', 'len')
                def second():
                    r.let('m', 'len')
                    r.move('12th', '18th', 'len')
                r.if_eq('block', one, first)
                r.if_eq('block', r.const(2), second)
                r.clean('12th')
            r.if_nonzero('len', row)
            r.setc('len', 0)
        r.if_nonzero('isnl', eol)
    r.loop('reading', char)
    # the 16th bowl: letter maps (codes, last character on top); 18th: floor plans
    # ---- seating chart: the 15th bowl, at depth c the room of letter c (-1 if none)
    r.setc('code', 256)
    def chart():
        r.let('cc', 'code', ('Remove', one))
        r.setc('idx', -1)
        def look():
            r.fold('z', '14th')
            r.put('z', '12th')
            r.if_eq('z', 'cc', lambda: r.let('idx', 'kk', ('Remove', one)))
        r.times('rooms', look, key='kk')
        r.move('12th', '14th', 'rooms')
        r.put('idx', '15th')
    r.loop('code', chart, dec=True)

    def lookup(code, dst):
        r.let('dd', code)
        r.let('dd2', code)
        r.loop('dd', lambda: (r.fold('z', '15th'), r.put('z', '12th')), dec=True)
        r.fold(dst, '15th')
        r.put(dst, '15th')
        r.loop('dd2', lambda: (r.fold('z', '12th'), r.put('z', '15th')), dec=True)
    lookup(r.const(84), 'troom')          # the guest of honour: T, else the first guest
    r.let('tt', 'troom', ('Add', one))
    r.if_zero('tt', lambda: r.setc('troom', 0))
    # ---- floor plans -> 2nd bowl as 0 (open) / 1 (wall), first cell on top
    r.let('cells', 'm', ('Combine', 'm'), ('Combine', 'rooms'))
    def floor():
        r.fold('z', '18th')
        r.let('z', r.const(46), ('Remove', 'z'), ('Divide', r.const(11)))
        r.put('z', '2nd')
    r.times('cells', floor)
    # ---- table plans -> 17th bowl as room numbers, first cell on top
    r.let('cells', 'n', ('Combine', 'n'), ('Combine', 'rooms'))
    def table():
        r.fold('code2', '16th')
        lookup('code2', 'z2')
        r.put('z2', '17th')
    r.times('cells', table)
    # ---- level 0: the spices of a cell, then a roast of every floor plan
    for _ in range(6):
        r.put(r.const(INF), '3rd')
    for _ in range(6):
        r.put(r.const(0), '3rd')

    def roast_all(side):
        def guest():
            r.let('gc', 'rooms', ('Remove', 'gk'))
            r.clean('4th')
            r.put(side, '4th')
            r.put('gc', '4th')
            r.emit('Serve with Roast Turkey.')
        r.times('rooms', guest, key='gk')
        r.clean('3rd')
        r.let('six', 'rooms', ('Combine', r.const(6)))
        r.move('1st', '3rd', 'six')
    roast_all('m')
    r.clean('2nd')
    r.let('cells', 'n', ('Combine', 'n'), ('Combine', 'rooms'))
    r.move('17th', '12th', 'cells')
    r.move('12th', '2nd', 'cells')
    # ---- the other roasts
    r.let('again', 'guests', ('Remove', one))
    r.loop('again', lambda: roast_all('n'), dec=True)
    # ---- the last roast: only the guest of honour
    r.clean('4th')
    r.put('n', '4th')
    r.put('troom', '4th')
    r.emit('Serve with Roast Turkey.')
    r.fold('sw', '1st')
    r.fold('answer', '1st')
    r.vars['newline'] = 'mulled wine'
    r.decl.append('10 ml mulled wine')
    r.emit('Put mulled wine into the 19th mixing bowl.')
    r.put('answer', '19th')
    r.emit('Pour contents of the 19th mixing bowl into the 1st baking dish.')
    return r


if __name__ == '__main__':
    print(christmas_feast().text())
    print()
    print()
    print(roast_turkey().text())
