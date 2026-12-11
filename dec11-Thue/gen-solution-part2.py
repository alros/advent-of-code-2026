#!/usr/bin/env python3
"""Generates solution-part2.t, the Thue program for part 2 (Thue has no comments, so the design
lives here).

    python3 gen-solution-part2.py > solution-part2.t

Input (stdin): the target value on the first line, then the instructions of part 1; an empty
line or end of input ends them.  Output: how many starting values of acc end at the target.

IDEA  Work backwards, keeping the possible values as disjoint, non-adjacent ranges.  For a line
  `acc = g(acc) if C` and a range R of values coming out of it, the values going in are
      A = R ∩ not-C            (the line was skipped)
      B = g⁻¹(R) ∩ C           (the line ran; g⁻¹(v) = v - X or X - v)
  A lies on one side of the threshold and B on the other, so only one A range and one B range
  can touch (across the threshold): one merge per line at most, and no sorting.  Different
  outputs come from different inputs, so the answer is the total size of the final ranges.
  (Keeping single values instead blows up: the real input has ~1.3e14 solutions in ~130k
  ranges.)

STATE  ⟪ ACC  pending-ranges  current-line  done-ranges  older-lines ...  ⊥
  numbers: `[` signed decimal digits `]`, most significant first, one symbol per column for
    -9..9 (◦ = 0, ➀..➈ = 1..9, ➊..➒ = -1..-9).  Columns may differ in sign ([➀➒] = 1), but
    |column| <= 9, so the sign of a number is the sign of its first non-zero column.
  ranges: `{` [lo] [hi] `}`.   ACC: a number (the final count).
  lines (newest first, so the next line to process is the leftmost):
      ‹ ⟅C_B⟆ ⟅X⟧ ⟅Y⟫ ⦅ slot ⦆ Ω      (no condition: ‹ ⟅⟆ ⟅X⟧ ⦅⦆ Ω)
    operands are numbers in ⟅..⟆ ⟅..⟧ ⟅..⟫ brackets; C_B is the threshold of the B part in the
    coordinates of the range (X+Y-1, X-Y+1, X+Y+1 or X-Y-1), computed when the line wakes up in
    the scratch number that the reader leaves after ‹.  Ω is the line's controller: one symbol
    per (line type, state); the 6 line types are relation < > or none, times form + or -.
  The line moves left through the pending ranges: the range next to it is handled and what
  survives is moved to its right; when nothing is pending the line deletes itself and the walker
  ↦ wakes the next line.  After the last one, the ranges are summed into ACC and ACC is printed.

ARITHMETIC on a number next to the line (or inside it during the prep):
  a train = begin token (b/ƀ add, ɓ/ƃ compare; ƀ ƃ skip the first `]` to reach lo) + one token
  per digit (⁰..⁹ +d, ₁..₉ -d) + W.  An emitter ⊕/⊖ walks right to left over an operand (⊖
  negates) sending the tokens; its digits become ①..⑲ and a restorer ρ turns them back.  The
  begin token puts a pointer before the target's `]`; tokens queue behind it and never overtake.
  add pointer ; ⨟ ⨾ (carry 0 +1 -1): adds token + carry to the column on its left, writes it,
    moves left; W flushes the carry and V walks to `[`, which reports γ.
  compare pointer ⑴..⑼ (carry, sign so far): computes the column of number - constant without
    writing it, moves left; at `[` W reports the sign of the difference: α + β - γ 0.
  So a comparison costs one train and changes nothing.

PER RANGE R, line with a condition (B half-line H_B, A half-line H_A = not-C):
  ŋ   is a range pending?  (‹ preceded by `}` yes, by ACC's `]` no -> finish the line)
  ϰ/ϗ copy R in place: R R'  (ϗ swaps lo/hi in the copy, for `X - acc` lines)
  B on R': compare the end that must lie in H_B with C_B (out -> κ delete); compare the other
    end: outside -> clamp it (χ clear, add C_B); equal or clamped = touches the threshold;
    then subtract X from both ends (or negate both, ν, and add X): B is finished.
  A on R: the same with Y, no transform.
  A finished range is moved (τ: picked char by char from its right end, carried across the
  line, put down after Ω).  A touching range goes into the slot instead (σ arms the side so
  that B,A ('<') or A,B ('>') ends up in order); when both are there, m deletes the two touching
  ends between them, and Ω hops left over the merged range, releasing it.
  No condition: B only (subtract X, or copy swapped, negate, add X, delete the original).
COUNT  ↦ reaches ⊥: Λ goes back to ACC, ψ/Ψ visit the ranges one by one: lo -= hi, lo -= 1,
  ACC -= lo (emitters that delete the number), then ACC is normalised to digits 0..9 (ℵ) and
  printed (¡).

Every phase is one moving marker or a queue of tokens that cannot overtake each other, so the
result does not depend on the order in which Thue applies rules (checked with thue.py -m random).
"""

import sys

DIG = '0123456789'
V19 = range(-9, 10)
COL = {v: ('◦' if v == 0 else chr(0x2780 + v - 1) if v > 0 else chr(0x278A - v - 1)) for v in V19}
NUMC = ''.join(COL[v] for v in V19)
USEDC = {v: chr(0x2460 + v + 9) for v in V19}            # ①..⑲
USED = ''.join(USEDC.values())
TOK = {d: ('⁰¹²³⁴⁵⁶⁷⁸⁹'[d] if d >= 0 else '₁₂₃₄₅₆₇₈₉'[-d - 1]) for d in V19}
TOKS = ''.join(TOK.values())
OPEN = '⟅'
CLOSE = {'C': '⟆', 'X': '⟧', 'Y': '⟫'}
CLOSES = ''.join(CLOSE.values())
XS, LEFTEND, BOTTOM = '‹', '⟪', '⊥'
RANGE = NUMC + '[]{}'
OPERAND = NUMC + USED + OPEN + CLOSES
PA = {0: ';', 1: '⨟', -1: '⨾'}
SIGNS = '+-0'
PC = {}
for i, (c, s) in enumerate([(c, s) for c in (-1, 0, 1) for s in SIGNS]):
    PC[c, s] = chr(0x2474 + i)                            # ⑴..⑼
BEG = {('A', 2): 'b', ('A', 1): 'ƀ', ('C', 2): 'ɓ', ('C', 1): 'ƃ'}
END, VV = 'W', 'V'
REP = {'+': 'α', '-': 'β', '0': 'γ'}
MREP = 'δ'
REPS = ''.join(REP.values()) + MREP
EK = {'+': '⊕', '-': '⊖'}                                 # emitter keeping the operand
ED = {'+': '⊞', '-': '⊟'}                                 # emitter deleting the number
RHO = 'ρ'
SL = {'E': '⦅', 'A': '⦇', 'B': '⦉'}                     # slot left: empty, holds A / B
SLARM = {'A': '⦃', 'B': '⦗', '*': '⦋'}                   # slot left armed: first A/B, second
SR = {'': '⦆', 'M': '⦊'}                                 # slot right: plain, armed
SLOTL, SLOTR = ''.join(SL.values()) + ''.join(SLARM.values()), ''.join(SR.values())
# commands sent left by a controller
QUERY, COPYN, COPYS, MOVE, DELETE, NEGATE = 'ŋ', 'ϰ', 'ϗ', 'τ', 'κ', 'ν'
CLEAR = {1: 'χ', 2: 'ҳ'}
RANGECMDS = QUERY + COPYN + COPYS + MOVE + DELETE + NEGATE + CLEAR[1] + CLEAR[2]
COPYWALK = {COPYN: 'ϟ', COPYS: 'ϡ'}
CPN, CPS1, CPS2, SKMID, SKEND, CEND = 'Ϙ', 'ϙ', 'Ϛ', '⊏', '⊐', 'ε'
CE = {c: chr(0x24B6 + i) for i, c in enumerate(RANGE)}   # carriers to the end / the line
CM = {c: chr(0x24D0 + i) for i, c in enumerate(NUMC + '[]')}   # carriers to the middle
PICKER, DELWALK, NEGWALK = 'Π', 'ķ', 'ѵ'
CLR = {'2a': 'ҫ', '1a': 'ӿ', '1b': 'ӽ', '1c': 'ӻ', 'd': 'ӂ'}
MERGE, ML, MR, MR2 = 'm', 'ɱ', 'ӎ', 'ӆ'
ARM = {('<', 'A'): 'σ', ('<', 'B'): 'ς', ('>', 'A'): 'ϲ', ('>', 'B'): 'ͻ'}
ACKM, FINISH = 'ͽ', 'φ'
RENAME, RENAME2 = 'ϱ', 'ϼ'
TRAIN = {}
for i, key in enumerate([(k, g, mode, p) for k in 'CXY' for g in '+-' for mode in 'AC'
                         for p in (1, 2)]):
    TRAIN[key] = chr(0x2C80 + i)                          # Coptic
TRAINS = ''.join(TRAIN.values())
WALK, LINEDEL, TDEL, GAMMA_S = '↦', '⌦', '⌫', 'Γ'
LAMBDA, LAMBDAI, PSIH = 'Λ', 'λ', 'ψ'
PSI = ['Ψ', 'Ϯ', 'ϯ', 'Ϭ']
NORM = {0: 'ℵ', 1: 'ℶ'}
STRIP, PRINTB = '¿', '¡'
PRINT = {v: chr(0x2776 + v) for v in range(10)}           # ❶..❿ print 0..9
READ, EOL = 'R', '⊣'
SLOT_EMPTY = SL['E'] + SR['']

TYPES = [('<', '+'), ('<', '-'), ('>', '+'), ('>', '-'), (None, '+'), (None, '-')]
_omega = iter(range(0x4E00, 0x9FFF))
OM = {}


def om(T, state):
    if (T, state) not in OM:
        OM[T, state] = chr(next(_omega))
    return OM[T, state]


STATES = ['s0', 's1', 's2', 's3', 's4', 's5', 's6', 's7', 's8', 'NXa+', 'NXa-', 'NXs+', 'NXs-',
          's9', 's10', 's11', 's12', 'T0', 'T+', 'T-']
for f in '+-':
    STATES += [f'C{i}{f}' for i in range(1, 6)]
    for rel in '<>':
        STATES += [f'C6{f}{rel}', f'NY{f}{rel}+', f'NY{f}{rel}-']
PHI = {s: chr(0x16A0 + i) for i, s in enumerate(STATES)}  # runes
OMT = {s: chr(0x0F00 + i) for i, s in enumerate(['T0', 'T1', 'T2'])}

rules = []


_lhs = {}


def r(lhs, rhs):
    if lhs in _lhs:                   # pass-through sets overlap: identical rules are fine
        if _lhs[lhs] != rhs:
            sys.exit(f'conflicting rules for {lhs!r}: {_lhs[lhs]!r} and {rhs!r}')
        return
    _lhs[lhs] = rhs
    rules.append((lhs, rhs))


def norm(x):                                              # -> (carry, digit), digit in -9..9
    return (1, x - 10) if x >= 10 else (-1, x + 10) if x <= -10 else (0, x)


def sgn(x):
    return '+' if x > 0 else '-' if x < 0 else '0'


def neg(g):
    return '-' if g == '+' else '+'


# ---------------------------------------------------------------- reader
def t(state, ch, emit, nxt):
    r(PHI[state] + ch, emit + PHI[nxt])


def col(d, sg):
    return COL[d if sg == '+' else -d]


def idle(T):
    return SLOT_EMPTY + GAMMA_S + om(T, 'idle')


for s in STATES:
    r(PHI[s] + ' ', PHI[s])
t('s0', 'a', XS + '[]', 's1')
for a, ch, b in [('s1', 'c', 's2'), ('s2', 'c', 's3'), ('s3', '=', 's4'), ('s4', 'a', 's5'),
                 ('s5', 'c', 's6'), ('s6', 'c', 's7'), ('s7', '+', 's8'),
                 ('s9', 'a', 's10'), ('s10', 'c', 's11'), ('s11', 'c', 's12')]:
    t(a, ch, '', b)
t('s4', '-', OPEN, 'NXs-')
t('s8', '-', OPEN, 'NXa-')
t('T0', '-', OPEN, 'T-')
for i, d in enumerate(DIG):
    t('s4', d, OPEN + COL[i], 'NXs+')
    t('s8', d, OPEN + COL[i], 'NXa+')
    t('T0', d, OPEN + COL[i], 'T+')
for sg in '+-':
    for i, d in enumerate(DIG):
        for st in ('NXa', 'NXs', 'T'):
            t(st + sg, d, col(i, sg), st + sg)
    r(PHI['NXa' + sg] + 'i', CLOSE['X'] + PHI['C1+'])
    r(PHI['NXa' + sg] + EOL, CLOSE['X'] + idle((None, '+')))
    r(PHI['NXs' + sg] + '-', CLOSE['X'] + PHI['s9'])
    r(PHI['T' + sg] + EOL, CLOSE['X'] + OMT['T0'])
r(PHI['s12'] + 'i', PHI['C1-'])
r(PHI['s12'] + EOL, idle((None, '-')))
for f in '+-':
    for a, ch, b in [('C1', 'f', 'C2'), ('C2', 'a', 'C3'), ('C3', 'c', 'C4'), ('C4', 'c', 'C5')]:
        t(a + f, ch, '', b + f)
    for rel in '<>':
        t('C5' + f, rel, '', f'C6{f}{rel}')
        t(f'C6{f}{rel}', '-', OPEN, f'NY{f}{rel}-')
        for i, d in enumerate(DIG):
            t(f'C6{f}{rel}', d, OPEN + COL[i], f'NY{f}{rel}+')
        for sg in '+-':
            for i, d in enumerate(DIG):
                t(f'NY{f}{rel}{sg}', d, col(i, sg), f'NY{f}{rel}{sg}')
            r(PHI[f'NY{f}{rel}{sg}'] + EOL, CLOSE['Y'] + idle((rel, f)))
r(READ, ':::')
for c in XS + '[]' + OPERAND + SLOTL + SLOTR:
    r(c + GAMMA_S, GAMMA_S + c)
r('}' + GAMMA_S, '}' + PHI['s0'] + READ + EOL)
r(PHI['s0'] + EOL, WALK)                                  # empty line / EOF: start
# the target: added into both ends of {[][]}, then the next line is read
r(CLOSE['X'] + OMT['T0'], CLOSE['X'] + TRAIN['X', '+', 'A', 2] + OMT['T1'])
r(REP['0'] + OMT['T1'], TRAIN['X', '+', 'A', 1] + OMT['T2'])
r(REP['0'] + OMT['T2'], TDEL)
for c in NUMC + USED + OPEN + CLOSE['X']:
    r(c + TDEL, TDEL)
r('}' + TDEL, '}' + PHI['s0'] + READ + EOL)

# ---------------------------------------------------------------- arithmetic
LINEPASS = XS + OPERAND + SL['E'] + SR['']                # what trains cross on their way
for tok in TOKS + END:
    for c in LINEPASS + '}]{[':
        r(c + tok, tok + c)
for b in (BEG['A', 2], BEG['C', 2]):
    for c in LINEPASS + '}[{':
        r(c + b, b + c)
for b in (BEG['A', 1], BEG['C', 1]):
    for c in LINEPASS + '}':
        r(c + b, b + c)
r(']' + BEG['A', 2], PA[0] + ']')
r(']' + BEG['C', 2], PC[0, '0'] + ']')
r(']' + BEG['A', 1], BEG['A', 2] + ']')
r(']' + BEG['C', 1], BEG['C', 2] + ']')
for d in V19:
    for cy, p in PA.items():                              # add
        for v, c in COL.items():
            cy2, v2 = norm(v + d + cy)
            r(c + p + TOK[d], PA[cy2] + COL[v2])
        cy2, v2 = norm(d + cy)
        r('[' + p + TOK[d], '[' + PA[cy2] + COL[v2])
    for (cy, s), p in PC.items():                         # compare
        for v, c in COL.items():
            cy2, v2 = norm(v + d + cy)
            r(c + p + TOK[d], PC[cy2, sgn(v2) if v2 else s] + c)
        cy2, v2 = norm(d + cy)
        r('[' + p + TOK[d], '[' + PC[cy2, sgn(v2) if v2 else s])
for cy in (1, -1):                                        # end of an add
    for v, c in COL.items():
        cy2, v2 = norm(v + cy)
        r(c + PA[cy] + END, PA[cy2] + END + COL[v2])
    r('[' + PA[cy] + END, '[' + VV + COL[cy])
r(PA[0] + END, VV)
for c in NUMC:
    r(c + VV, VV + c)
r('[' + VV, '[' + REP['0'])
for (cy, s), p in PC.items():                             # end of a compare
    for v, c in COL.items():
        cy2, v2 = norm(v + cy)
        r(c + p + END, PC[cy2, sgn(v2) if v2 else s] + END + c)
    r('[' + p + END, '[' + REP[sgn(cy) if cy else s])
r('[' + COL[0], '[')                                      # strip a leading zero column
# emitters
for g in '+-':
    for v in V19:
        r(COL[v] + EK[g], TOK[v if g == '+' else -v] + EK[g] + USEDC[v])
        r(COL[v] + ED[g], TOK[v if g == '+' else -v] + ED[g])
    r(OPEN + EK[g], END + OPEN + RHO)
    r('[' + ED[g], END)
for v in V19:
    r(RHO + USEDC[v], COL[v] + RHO)
for c in CLOSES:
    r(RHO + c, c)
# reports travel right
REPPASS = RANGE + XS + OPERAND + SLOTL + SLOTR
for rep in REPS:
    for c in REPPASS:
        r(rep + c, c + rep)

# ---------------------------------------------------------------- commands
CMDPASS = SLOTL + SLOTR + RANGE + OPERAND
for cmd in RANGECMDS:
    for c in CMDPASS:
        r(c + cmd, cmd + c)
for (k, g, mode, p), cmd in TRAIN.items():
    for c in CMDPASS:
        if c != CLOSE[k]:
            r(c + cmd, cmd + c)
    r(CLOSE[k] + cmd, BEG[mode, p] + EK[g] + CLOSE[k])
# query
r('}' + XS + QUERY, '}' + XS + REP['+'])
r(']' + XS + QUERY, ']' + XS + REP['-'])
# copy
for cmd in (COPYN, COPYS):
    r('}' + XS + cmd, COPYWALK[cmd] + '}{' + SKMID + SKEND + XS)
    for c in NUMC + '[]':
        r(c + COPYWALK[cmd], COPYWALK[cmd] + c)
r('{' + COPYWALK[COPYN], '{' + CPN)
r('{' + COPYWALK[COPYS], '{' + CPS1)
for c in NUMC + '[]':
    r(CPN + c, c + CPN + CE[c])
    r(CPS2 + c, c + CPS2 + CM[c])
for c in NUMC + '[':
    r(CPS1 + c, c + CPS1 + CE[c])
r(CPS1 + ']', ']' + CPS2 + CE[']'])
for cp in (CPN, CPS2):
    r(cp + '}', CEND + '}')
CEPASS = RANGE + XS + OPERAND + SL['E'] + SL['A'] + SL['B'] + SR[''] + SKMID
for c in CEPASS:
    for cr in CE.values():
        r(cr + c, c + cr)
for c in RANGE:
    for cr in CM.values():
        r(cr + c, c + cr)
    r(CEND + c, c + CEND)
for c, cr in CE.items():
    r(cr + SKEND, c + SKEND)
for c, cr in CM.items():
    r(cr + SKMID, c + SKMID)
r(CEND + SKMID, CEND)
r(CEND + SKEND, '}' + REP['0'])
# move (the carriers are put down by the controller or the slot)
r('}' + XS + MOVE, PICKER + CE['}'] + XS)
for c in NUMC + '[]':
    r(c + PICKER, PICKER + CE[c])
r('{' + PICKER, CE['{'])
# delete
r('}' + XS + DELETE, DELWALK + XS)
for c in NUMC + '[]':
    r(c + DELWALK, DELWALK)
r('{' + DELWALK, REP['0'])
# clear an end
r('}' + XS + CLEAR[2], CLR['2a'] + '}' + XS)
r(']' + CLR['2a'], CLR['d'] + ']')
r('}' + XS + CLEAR[1], CLR['1a'] + '}' + XS)
r(']' + CLR['1a'], CLR['1b'] + ']')
for c in NUMC:
    r(c + CLR['1b'], CLR['1b'] + c)
    r(c + CLR['d'], CLR['d'])
r('[' + CLR['1b'], CLR['1c'] + '[')
r(']' + CLR['1c'], CLR['d'] + ']')
r('[' + CLR['d'], '[')
# negate both ends
r('}' + XS + NEGATE, NEGWALK + '}' + XS)
for v in V19:
    r(COL[v] + NEGWALK, NEGWALK + COL[-v])
for c in '[]':
    r(c + NEGWALK, NEGWALK + c)
r('{' + NEGWALK, '{' + REP['0'])
# slot ⦅..⦆ between the operands and Ω.  The first touching range is put between ⦅ and ⦆
# (deposited right of an armed ⦅); a second one goes right of an armed ⦅ (it belongs on the
# left) or right of an armed ⦆ (it belongs on the right; the ⦆ is dropped, release restores it).
for (rel, kind), cmd in ARM.items():
    for c in SR[''] + RANGE:
        r(c + cmd, cmd + c)
    first = 'B' if rel == '<' else 'A'
    other = 'B' if kind == 'A' else 'A'
    r(SL['E'] + cmd, SLARM[kind] + REP['0'])
    if kind == first:
        r(SL[other] + cmd, SLARM['*'] + REP['0'])
    else:
        r(SL[other] + cmd, SL['E'] + ACKM)
for c in RANGE:
    r(ACKM + c, c + ACKM)
r(ACKM + SR[''], SR['M'] + REP['0'])
for c in NUMC + '[]}':
    for m in list(SLARM.values()) + [SR['M']]:
        r(CE[c] + m, m + c)
for k in 'AB':
    r(CE['{'] + SLARM[k], SL[k] + '{' + REP['0'])
r(CE['{'] + SLARM['*'], SL['E'] + '{' + MREP)
r(CE['{'] + SR['M'], '{' + MREP)
for c in SR[''] + NUMC + '[]}':
    r(c + MERGE, MERGE + c)
r('}{' + MERGE, ML)
r(']' + ML, ML)
for c in NUMC:
    r(c + ML, ML)
    r(MR2 + c, MR2)
r('[' + ML, MR)
r(MR + '[', MR2)
r(MR2 + ']', REP['0'])
for c in SR[''] + RANGE:
    r(c + FINISH, FINISH + c)
r(SL['E'] + FINISH, SL['E'] + REP['0'])
r(SL['A'] + FINISH, SL['E'] + MREP)
r(SL['B'] + FINISH, SL['E'] + MREP)
# rename the scratch number into the C operand
for c in SLOTL + SLOTR + OPERAND:
    r(c + RENAME, RENAME + c)
r(']' + RENAME, RENAME2 + CLOSE['C'])
for c in NUMC:
    r(c + RENAME2, RENAME2 + c)
r('[' + RENAME2, OPEN + REP['0'])

# ---------------------------------------------------------------- controllers
for c in RANGE + XS + OPERAND + SLOTL + SLOTR:
    r(WALK + c, c + WALK)
for c in OPERAND + SLOTL + SLOTR:
    r(c + LINEDEL, LINEDEL)
r(XS + LINEDEL, WALK)


def ctl(T, state, inp, out, nxt):
    r(inp + om(T, state), out + om(T, nxt))


def deposit(T, state, out, nxt):
    for c in NUMC + '[]}':
        r(CE[c] + om(T, state), om(T, state) + c)
    r(CE['{'] + om(T, state), out + om(T, nxt) + '{')


def release(T, state, out, nxt):          # hop left over the slot contents, restore ⦆
    for c in RANGE:
        r(c + om(T, state), om(T, state) + c)
    r(SR[''] + om(T, state), om(T, state))
    r(SL['E'] + om(T, state), SL['E'] + SR[''] + out + om(T, nxt))


def tr(k, g, mode, p):
    return TRAIN[k, g, mode, p]


def finish(T):
    ctl(T, 'Q', REP['-'], FINISH, 'FIN')
    r(REP['0'] + om(T, 'FIN'), LINEDEL)
    r(MREP + om(T, 'FIN'), om(T, 'FREL'))
    for c in RANGE:
        r(c + om(T, 'FREL'), om(T, 'FREL') + c)
    r(SR[''] + om(T, 'FREL'), om(T, 'FREL'))
    r(SL['E'] + om(T, 'FREL'), LINEDEL)


def halfline(H, swapped):
    lo, hi = (2, 1) if swapped else (1, 2)
    if H == 'LB':                     # [C, inf): hi must be >= C, lo is clamped up to C
        return hi, lo, '-'
    return lo, hi, '+'                # (-inf, C]: lo must be <= C, hi is clamped down to C


for T in TYPES:
    rel, form = T
    if rel is None:
        r(WALK + om(T, 'idle'), RENAME + om(T, 'P4'))
        ctl(T, 'P4', REP['0'], QUERY, 'Q')
        finish(T)
        if form == '+':
            ctl(T, 'Q', REP['+'], tr('X', '-', 'A', 2), 'N1')
            ctl(T, 'N1', REP['0'], tr('X', '-', 'A', 1), 'N2')
            ctl(T, 'N2', REP['0'], MOVE, 'NMOV')
            deposit(T, 'NMOV', QUERY, 'Q')
        else:
            ctl(T, 'Q', REP['+'], COPYS, 'N0')
            ctl(T, 'N0', REP['0'], NEGATE, 'N1')
            ctl(T, 'N1', REP['0'], tr('X', '+', 'A', 2), 'N2')
            ctl(T, 'N2', REP['0'], tr('X', '+', 'A', 1), 'N3')
            ctl(T, 'N3', REP['0'], MOVE, 'NMOV')
            deposit(T, 'NMOV', DELETE, 'N4')
            ctl(T, 'N4', REP['0'], QUERY, 'Q')
        continue
    s = '+' if form == '+' else '-'
    tt = s if rel == '>' else neg(s)
    # prep: C_B = X + s*Y + t into the scratch number
    r(WALK + om(T, 'idle'), tr('X', '+', 'A', 2) + om(T, 'P1'))
    ctl(T, 'P1', REP['0'], tr('Y', s, 'A', 2), 'P2')
    ctl(T, 'P2', REP['0'], BEG['A', 2] + TOK[1 if tt == '+' else -1] + END, 'P3')
    ctl(T, 'P3', REP['0'], RENAME, 'P4')
    ctl(T, 'P4', REP['0'], QUERY, 'Q')
    finish(T)
    HA = 'LB' if rel == '<' else 'UB'
    HB = 'UB' if (form == '+') == (rel == '<') else 'LB'
    tB, cB, outB = halfline(HB, form == '-')
    tA, cA, outA = halfline(HA, False)
    ctl(T, 'Q', REP['+'], COPYS if form == '-' else COPYN, 'CPY')
    ctl(T, 'CPY', REP['0'], tr('C', '-', 'C', tB), 'B1')
    startA = tr('Y', '-', 'C', tA)
    for x in SIGNS:
        if x == outB:
            ctl(T, 'B1', REP[x], DELETE, 'BDEL')
        else:
            ctl(T, 'B1', REP[x], tr('C', '-', 'C', cB), 'B2')
        if x == outA:
            ctl(T, 'A1', REP[x], DELETE, 'ADEL')
        else:
            ctl(T, 'A1', REP[x], tr('Y', '-', 'C', cA), 'A2')
    ctl(T, 'BDEL', REP['0'], startA, 'A1')
    ctl(T, 'ADEL', REP['0'], QUERY, 'Q')
    first_transform = (tr('X', '-', 'A', 2), 'BT1') if form == '+' else (NEGATE, 'BN')
    for x in SIGNS:
        touch = 't' if x in (outB, '0') else 'n'
        if x == outB:                                     # outside: clamp to C_B
            ctl(T, 'B2', REP[x], CLEAR[cB] + tr('C', '+', 'A', cB), 'BCL' + touch)
        else:
            ctl(T, 'B2', REP[x], first_transform[0], first_transform[1] + touch)
        touch = 't' if x in (outA, '0') else 'n'
        if x == outA:
            ctl(T, 'A2', REP[x], CLEAR[cA] + tr('Y', '+', 'A', cA), 'ACL' + touch)
        elif touch == 't':
            ctl(T, 'A2', REP[x], ARM[rel, 'A'], 'AARM')
        else:
            ctl(T, 'A2', REP[x], MOVE, 'AMOV')
    gX = '-' if form == '+' else '+'
    for touch in 'tn':
        ctl(T, 'BCL' + touch, REP['0'], first_transform[0], first_transform[1] + touch)
        ctl(T, 'BN' + touch, REP['0'], tr('X', '+', 'A', 2), 'BT1' + touch)
        ctl(T, 'BT1' + touch, REP['0'], tr('X', gX, 'A', 1), 'BT2' + touch)
    ctl(T, 'BT2n', REP['0'], MOVE, 'BMOV')
    deposit(T, 'BMOV', startA, 'A1')
    ctl(T, 'BT2t', REP['0'], ARM[rel, 'B'], 'BARM')
    ctl(T, 'BARM', REP['0'], MOVE, 'BSLOT')
    ctl(T, 'BSLOT', REP['0'], startA, 'A1')
    ctl(T, 'BSLOT', MREP, MERGE, 'BMRG')
    ctl(T, 'BMRG', REP['0'], '', 'BREL')
    release(T, 'BREL', startA, 'A1')
    ctl(T, 'ACLt', REP['0'], ARM[rel, 'A'], 'AARM')
    ctl(T, 'ACLn', REP['0'], MOVE, 'AMOV')
    deposit(T, 'AMOV', QUERY, 'Q')
    ctl(T, 'AARM', REP['0'], MOVE, 'ASLOT')
    ctl(T, 'ASLOT', REP['0'], QUERY, 'Q')
    ctl(T, 'ASLOT', MREP, MERGE, 'AMRG')
    ctl(T, 'AMRG', REP['0'], '', 'AREL')
    release(T, 'AREL', QUERY, 'Q')

# ---------------------------------------------------------------- count and print
r(WALK + BOTTOM, LAMBDA + BOTTOM)
r('}' + LAMBDA, LAMBDAI + '}')
for c in NUMC + '[]':
    r(c + LAMBDAI, LAMBDAI + c)
r('{' + LAMBDAI, LAMBDA + '{')
r(']' + LAMBDA, ']' + PSIH)
for c in NUMC + '[]{':
    r(PSIH + c, c + PSIH)
r(PSIH + '}', '}' + PSI[0])
r(']}' + PSI[0], BEG['A', 2] + ED['-'] + '}' + PSI[1])        # lo -= hi
r(REP['0'] + PSI[1], BEG['A', 2] + TOK[-1] + END + PSI[2])     # lo -= 1
r(']}' + REP['0'] + PSI[2], BEG['A', 2] + ED['-'] + '}' + PSI[3])   # ACC -= lo
r('{}' + REP['0'] + PSI[3], PSIH)
r(']' + PSIH + BOTTOM, NORM[0] + ']')
for b in (0, 1):
    for v, c in COL.items():
        x = v - b
        r(c + NORM[b], NORM[1 if x < 0 else 0] + COL[x + 10 if x < 0 else x])
r('[' + NORM[0], STRIP)
r(LEFTEND + STRIP, STRIP)
r(STRIP + COL[0], STRIP)
for v in range(1, 10):
    r(STRIP + COL[v], PRINTB + COL[v])
r(STRIP + ']', PRINTB + COL[0] + ']')
for v in range(10):
    r(PRINTB + COL[v], PRINTB + PRINT[v])
    r(PRINT[v], '~' + str(v))
r(PRINTB + ']', '~')

# ---------------------------------------------------------------- emit
seen = {}
for i, (l, rh) in enumerate(rules):
    if l in seen:
        sys.exit(f'duplicate lhs {l!r}: {rules[seen[l]]} and {(l, rh)}')
    seen[l] = i
out = sys.stdout
out.reconfigure(encoding='utf-8')
for l, rh in rules:
    out.write(f'{l}::={rh}\n')
out.write('::=\n')
out.write(LEFTEND + '[]{[][]}' + PHI['T0'] + READ + EOL + BOTTOM + '\n')
if '--states' in sys.argv:
    for (T, st), ch in OM.items():
        print(ch, T, st, file=sys.stderr)
