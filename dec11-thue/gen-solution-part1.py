#!/usr/bin/env python3
"""Generates solution-part1.t, the Thue program (Thue has no comments, so the design lives here).

    python3 gen-solution-part1.py > solution-part1.t

Input (stdin, one line read by each `:::`): the starting value of acc, then one instruction per
line; an empty line or end of input ends the program, which prints acc.

    acc = acc + X [if acc < Y | if acc > Y]
    acc = X - acc [if acc < Y | if acc > Y]          (X, Y: integers, possibly negative)

STATE  `[` acc `]` instruction-area
  acc: decimal columns, most significant first, each a run of units followed by `,`.
  A unit is `o` (+1) or `x` (-1); a column never mixes them and holds at most 9 units, so the
  value is sum(col * 10^k) and its sign is the sign of the first non-empty column.  `[]` is 0.
  E.g. 3545 = [ooo,ooooo,oooo,ooooo,]  and  -207 = [xx,,xxxxxxx,] (mixed signs are allowed:
  [o,x,] = 9).

READING  `]` Φ0 `R` `⊣`: R::=::: puts the next line between the reader Φ and ⊣.  Φ is a finite
  state transducer (one symbol per state) walking right, deleting spaces and turning the text
  into the cooked line  ⊢ X σx [⊢ Y σy] Γ  where X, Y are the digits, σx in A B C D says
  (sign of X, form: A=+add B=-add C=+sub D=-sub), σy in L M G H says (sign of Y, relation:
  L=+< M=-< G=+> H=->), and Γ is the controller.  The first line (the starting value) is read
  as if it were `acc = acc + <line>`.  `Φ0 ⊣` (empty line / EOF) starts the final output.

ADDING an operand  ⊢ d1..dm σ  to acc: an emitter sits after dm and walks left; for each digit d
  it emits d tokens `p` (+1) or `q` (-1), then a shift token `S`; at ⊢ it emits the end token `W`.
  Before them a begin token `b` turns the last `,` of acc into the pointer `;`.  Tokens walk left
  through everything (they never overtake each other), land at `;` as pending units P/Q at the
  end of the pointer column, which resolve with carries:  ,ooooooooo P -> P,  (column 9+1 = 0,
  carry 1 left), `[ooooooooo P` -> `[o,` (new column), `oo P` -> `ooo`, `x P` -> `` ...
  `S` at `;` moves the pointer one column left (creating a column at `[` if needed).  `W` at `;`
  restores `,` and walks to `[` behind any carries, so when it gets there the sum is complete.
  Then the probe Z walks right, skips empty columns and reports the sign of acc to the waiting
  marker in the instruction area with α (+), β (-) or γ (0).

LINE CONTROL
  σy Γ : emit -Y (emitter E1: digits -> used digits ⓪..⑨), wait ω; on report r re-emit +Y
         (E2: used digits deleted), wait ψr; on the next report keep the line (Γ) if r agrees
         with the relation, otherwise delete it (κ).
  σx Γ : form C/D first negates acc (ν sweeps o<->x, then a report arrives at χ); then emit X
         (E3: digits deleted), wait φ; on the report delete what is left (κ) and read the next
         line.
  Every multi-step phase is a single marker moving or a queue of tokens that cannot overtake each
  other, so the result does not depend on the order in which Thue picks rules (thue.py -m random).

OUTPUT  Φ0⊣ -> ζ walks to `[`, z finds the sign, y walks to `]`, then U (positive / zero) or N
  (negative) sweeps right to left making every column take the overall sign (borrowing from the
  column on the left), `(` strips leading empty columns, `{` prints `-` if needed and each column
  (head `g`), and `{]` prints the newline.
"""

DIG = '0123456789'
USED = '⓪①②③④⑤⑥⑦⑧⑨'
SX = {('+', 'add'): 'A', ('-', 'add'): 'B', ('+', 'sub'): 'C', ('-', 'sub'): 'D'}
SY = {('+', '<'): 'L', ('-', '<'): 'M', ('+', '>'): 'G', ('-', '>'): 'H'}
REPORT = {'+': 'α', '-': 'β', '0': 'γ'}
# emitters: E1 raw->used, E2 used->deleted, E3 raw->deleted; by sign of the tokens
E1 = {'+': 'ⓔ', '-': 'ⓕ'}
E2 = {'+': 'ⓖ', '-': 'ⓗ'}
E3 = {'+': 'ⓘ', '-': 'ⓙ'}
W1, W3, W4 = 'ω', 'φ', 'χ'          # waits: after -Y, after X, after negation
W2 = {r: 'ψ' + c for r, c in zip('+-0', 'ⓐⓑⓒ')}   # after +Y, remembering the first report
GAMMA, KAPPA, NU, BEGIN = 'Γ', 'κ', 'ν', 'b'
OPSTART, EOL, READ = '⊢', '⊣', 'R'

COOKED = DIG + USED + OPSTART + ''.join(SX.values()) + ''.join(SY.values())
ACC = 'ox,'

STATES = ['s0', 's1', 's2', 's3', 's4', 's5', 's6', 's7', 's8', 'NXa+', 'NXa-', 'NXs+', 'NXs-',
          's9', 's10', 's11', 's12', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6<', 'C6>',
          'NY<+', 'NY<-', 'NY>+', 'NY>-']
PHI = {s: chr(0x24B6 + i) for i, s in enumerate(STATES)}   # Ⓐ Ⓑ ...

rules = []


def r(lhs, rhs):
    rules.append((lhs, rhs))


def tokens(d, g):
    return ('p' if g == '+' else 'q') * d + 'S'


def neg(g):
    return '-' if g == '+' else '+'


# ---------------------------------------------------------------- reader (transducer)
def t(state, ch, emit, nxt):
    r(PHI[state] + ch, emit + PHI[nxt])


for s in STATES:
    r(PHI[s] + ' ', PHI[s])
for a, ch, b in [('s0', 'a', 's1'), ('s1', 'c', 's2'), ('s2', 'c', 's3'), ('s3', '=', 's4'),
                 ('s4', 'a', 's5'), ('s5', 'c', 's6'), ('s6', 'c', 's7'), ('s7', '+', 's8'),
                 ('s9', 'a', 's10'), ('s10', 'c', 's11'), ('s11', 'c', 's12'),
                 ('C1', 'f', 'C2'), ('C2', 'a', 'C3'), ('C3', 'c', 'C4'), ('C4', 'c', 'C5'),
                 ('C5', '<', 'C6<'), ('C5', '>', 'C6>')]:
    t(a, ch, '', b)
t('s4', '-', OPSTART, 'NXs-')
t('s8', '-', OPSTART, 'NXa-')
for d in DIG:
    t('s4', d, OPSTART + d, 'NXs+')
    t('s8', d, OPSTART + d, 'NXa+')
for sg in '+-':
    for d in DIG:
        t('NXa' + sg, d, d, 'NXa' + sg)
        t('NXs' + sg, d, d, 'NXs' + sg)
    r(PHI['NXa' + sg] + 'i', SX[sg, 'add'] + PHI['C1'])
    r(PHI['NXa' + sg] + EOL, SX[sg, 'add'] + GAMMA)
    r(PHI['NXs' + sg] + '-', SX[sg, 'sub'] + PHI['s9'])
r(PHI['s12'] + 'i', PHI['C1'])
r(PHI['s12'] + EOL, GAMMA)
for rel in '<>':
    r(PHI['C6' + rel] + '-', OPSTART + PHI['NY' + rel + '-'])
    for d in DIG:
        r(PHI['C6' + rel] + d, OPSTART + d + PHI['NY' + rel + '+'])
    for sg in '+-':
        for d in DIG:
            t('NY' + rel + sg, d, d, 'NY' + rel + sg)
        r(PHI['NY' + rel + sg] + EOL, SY[sg, rel] + GAMMA)
r(READ, ':::')
r(PHI['s0'] + EOL, 'ζ')                       # empty line / EOF: output

# ---------------------------------------------------------------- tokens travelling left
LEFT = [BEGIN, 'p', 'q', 'S', 'W', NU]
for tok in LEFT:
    for c in COOKED:
        r(c + tok, tok + c)
for tok in 'pqSW':
    r(']' + tok, tok + ']')
    for c in ACC:
        r(c + tok, tok + c)
r(',]' + BEGIN, ';]')
r('[]' + BEGIN, '[;]')
# landing and pending units
r(';p', 'P;')
r(';q', 'Q;')
for u, v, pend in [('o', 'x', 'P'), ('x', 'o', 'Q')]:
    for k in range(9):
        for bnd in ',[':
            r(bnd + u * k + pend, bnd + u * (k + 1))
    r(',' + u * 9 + pend, pend + ',')
    r('[' + u * 9 + pend, '[' + u + ',')
    r(v + pend, '')
# pointer shift
r(';S', 'T,')
r('oT', 'To')
r('xT', 'Tx')
r(',T', ';')
r('[T', '[;')
# end of an addition
r(';W', 'V,')
for c in ACC:
    r(c + 'V', 'V' + c)
r('[V', '[Z')
r('[,', '[')                                   # strip a leading empty column
# negation
r(']' + NU, NU + ']')
r('o' + NU, NU + 'x')
r('x' + NU, NU + 'o')
r(',' + NU, NU + ',')
r('[' + NU, '[Z')
# probe and reports travelling right
r('Z,', ',Z')
r('Zo', 'o' + REPORT['+'])
r('Zx', 'x' + REPORT['-'])
r('Z]', REPORT['0'] + ']')
for rep in REPORT.values():
    for c in ACC + ']' + COOKED:
        r(rep + c, c + rep)

# ---------------------------------------------------------------- line control
for (sg, rel), sy in SY.items():
    r(sy + GAMMA, BEGIN + E1[neg(sg)] + sy + W1)
    for rs, rep in REPORT.items():
        r(sy + rep + W1, BEGIN + E2[sg] + sy + W2[rs])
        keep = (rs == '-') if rel == '<' else (rs == '+')
        for rep2 in REPORT.values():
            r(sy + rep2 + W2[rs], GAMMA if keep else KAPPA)
for (sg, form), sx in SX.items():
    if form == 'add':
        r(sx + GAMMA, BEGIN + E3[sg] + sx + W3)
    else:
        r(sx + GAMMA, NU + sx + W4)
        for rep in REPORT.values():
            r(sx + rep + W4, BEGIN + E3[sg] + sx + W3)
    for rep in REPORT.values():
        r(sx + rep + W3, KAPPA)
for g in '+-':
    for i, d in enumerate(DIG):
        r(d + E1[g], tokens(i, g) + E1[g] + USED[i])
        r(USED[i] + E2[g], tokens(i, g) + E2[g])
        r(d + E3[g], tokens(i, g) + E3[g])
    r(OPSTART + E1[g], 'W' + OPSTART)
    r(OPSTART + E2[g], 'W')
    r(OPSTART + E3[g], 'W')
for c in COOKED:
    r(c + KAPPA, KAPPA)
r(']' + KAPPA, ']' + PHI['s0'] + READ + EOL)

# ---------------------------------------------------------------- output
r(']ζ', 'ζ]')
for c in ACC:
    r(c + 'ζ', 'ζ' + c)
r('[ζ', '[z')
r('z,', ',z')
r('zo', 'oy')
r('zx', 'xŷ')
r('z]', 'U]')
for y, sweep in [('y', 'U'), ('ŷ', 'N')]:
    for c in ACC:
        r(y + c, c + y)
    r(y + ']', sweep + ']')
for sw, bw, u, v in [('U', 'Ů', 'o', 'x'), ('N', 'Ň', 'x', 'o')]:
    r(',' + sw, sw + ',')
    r(u + sw, sw + u)
    r(v + sw, bw + u * 9)          # this column has the wrong sign: +10 here ...
    r(v + bw + u, bw)              # ... cancel
    r(u + ',' + bw, sw + ',')      # ... and -1 on the column to the left
    r(v + ',' + bw, v + v + sw + ',')
    r(',,' + bw, ',' + v + sw + ',')
    r('[' + sw, '(')
r('(,', '(')
r('(o', '{o')
r('(x', '{μx')
r('(]', '{,]')
r('μ', '~-')
for c in 'ox,':
    r('{' + c, '{g' + c)
for k in range(10):
    r('g' + 'o' * k + ',', '~' + str(k))
    if k:
        r('g' + 'x' * k + ',', '~' + str(k))
r('{]', '~')

# ---------------------------------------------------------------- emit
lhs_seen = set()
for l, _ in rules:
    assert l not in lhs_seen, l
    lhs_seen.add(l)
for l, rh in rules:
    print(f'{l}::={rh}')
print('::=')
print('[]' + PHI['s8'] + READ + EOL)
