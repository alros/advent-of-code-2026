#!/usr/bin/env python3
"""Generates solution-part2.t, the Thue program for part 2 (Thue has no comments, so the design
lives here).

    python3 gen-solution-part2.py > solution-part2.t

Input (stdin): the target value on the first line, then the instructions of part 1; an empty
line or end of input ends them.  Output: how many starting values of acc end at the target.

IDEA  Work backwards.  For a line and a value t that must come out of it, the value going in is
  either t itself (the line was skipped: it has a condition and t fails it) or B = t - X (for
  `acc + X`) / X - t (for `X - acc`) if B meets the condition (or there is none).  Different
  outputs have different inputs and the two branches exclude each other, so the answer is the
  number of values left after the first line: no duplicates to remove.

STATE  ⟪ pending-values  current-line  done-values  older-lines ...  ⊥ counter
  values: `[` signed decimal digits `]`, most significant first, one symbol per column for
  -9..9 (◦ = 0, ➀..➈ = 1..9, ➊..➒ = -1..-9).  Columns may differ in sign ([➀➒] = 10 - 9 = 1),
  but |column| <= 9, so the sign of a value is the sign of its first non-zero column.
  lines (stored newest first, so the line to process next is the leftmost):
      ‹ X σx [⊢ Y σy] Ω      ‹ starts X; σx in A B C D = sign of X and form (A +add, B -add,
                             C +sub, D -sub); σy in L M G H = sign of Y and relation (L +<,
                             M -<, G +>, H ->); Ω is the line's controller (one symbol per state).
  The line moves left through the pending values: each value next to it is handled and what
  survives is moved to its right; when nothing is pending the line is deleted and the values
  are pending for the next line.

READING  the target goes through a small transducer and is added into `[]`.  Each later line is
  cooked by part 1's transducer into the form above (Ω idle), and the reader is put back
  between the values and that line, so lines pile up newest first.  The empty line / EOF starts
  the walker ↦, which wakes the first line's controller.

ARITHMETIC  on the value next to the line.  A begin token b puts the pointer `;` before its `]`.
  An emitter walks right to left over an operand and sends one token per digit (⁰..⁹ = +d,
  ⓿..❾ = -d), then W.  The tokens walk left in a queue; at the pointer one rule adds the digit
  and the carry held by the pointer (`;` 0, ⨟ +1, ⨾ -1) to the column on its left, writes the
  new digit, and moves the pointer one column left with the new carry (a missing column at `[`
  counts as 0).  W flushes the carry, then V walks to `[` and the probe Z reports the sign of
  the first non-zero column (α + β - γ 0) to whatever waits on the right.  The emitter keeps the
  operand: digits become ⓪..⑨ and a restorer ρ turns them back.
  (Part 1 stores one unary symbol per unit, which it needs for printing; here values are never
  printed, and one symbol per column makes copying and moving values ~5x cheaper.)

PER VALUE, a line with a condition (controller states Ж..Ш):
  ŋ query: is there a pending value? (looks left of ‹: `]` yes, `⟪` no -> delete the line)
  ϰ copy the value t:  [t] -> [t][t]  (walk to `[`, then a copier sends one carrier Ⓐ..Ⓤ per
    symbol, which rebuild it)
  ƞ compute B on the copy: add -X, or negate (ν) then add X
  η test the condition on B (add -Y, probe, add +Y back, verdict ✓/✗ from the relation)
  ✓ -> τ move it to the right of the line (picked char by char from its right end, carried
       across, deposited after Ω);  ✗ -> κ delete it
  η test the condition on t:  ✗ -> move it (branch "skipped") ;  ✓ -> delete it
  and again from ŋ.  A line without a condition: ŋ, ƞ (B in place), τ, again.
COUNT  after the last line the walker reaches ⊥: values are deleted one by one, each sending
  an increment into a decimal counter kept least significant digit first (so carries only move
  right and increments queue behind each other), which is then printed from its right end.

Every phase is one moving marker or a queue of tokens that cannot overtake each other, so the
result does not depend on the order in which Thue applies rules (checked with thue.py -m random).
"""

DIG = '0123456789'
USED = '⓪①②③④⑤⑥⑦⑧⑨'
SX = {('+', 'add'): 'A', ('-', 'add'): 'B', ('+', 'sub'): 'C', ('-', 'sub'): 'D'}
SY = {('+', '<'): 'L', ('-', '<'): 'M', ('+', '>'): 'G', ('-', '>'): 'H'}
REPORT = {'+': 'α', '-': 'β', '0': 'γ'}
EMIT = {'+': 'ⓔ', '-': 'ⓕ'}         # emitter that keeps the operand
EMITD = {'+': 'ⓘ', '-': 'ⓙ'}        # emitter that deletes it (target only)
RESTORE = 'ρ'
XSTART, YSTART, LEFTEND, BOTTOM = '‹', '⊢', '⟪', '⊥'
LS = DIG + USED + XSTART + YSTART + ''.join(SX.values()) + ''.join(SY.values())  # line symbols
# a value is `[` signed digits `]`, most significant first, one symbol per column (-9..9)
COL = {v: ('◦' if v == 0 else chr(0x2780 + v - 1) if v > 0 else chr(0x278A - v - 1))
       for v in range(-9, 10)}                 # ◦ ➀..➈ ➊..➒
NUMC = ''.join(COL[v] for v in range(-9, 10))
PTR = {0: ';', 1: '⨟', -1: '⨾'}               # pointer, with the carry it holds
# commands sent left by a controller
QUERY, COPY, NEGATE, CALCB, TEST, MOVE, DELETE, BEGIN = 'ŋ', 'ϰ', 'ν', 'ƞ', 'η', 'τ', 'κ', 'b'
COPYWALK, COPIER, COPYEND, PICKER, DELWALK = 'ϗ', 'Ϙ', '⊐', 'Π', 'ķ'
CARRY = {c: chr(0x24B6 + i) for i, c in enumerate(NUMC + '[]')}   # Ⓐ..Ⓤ
CARRYEND = 'ε'
NEGWAIT = {'+': 'ϑ', '-': 'ϐ'}
TW1 = 'ω'                                      # test: waiting for the -Y report
TW2 = {'+': 'ⓐ', '-': 'ⓑ', '0': 'ⓒ'}          # test: waiting for the +Y report, first report
YES, NO = '✓', '✗'
# controller states
IDLE = 'Ω'
C = {k: c for k, c in zip(['query', 'copy', 'calcb', 'testb', 'moveb', 'delb', 'testt', 'delt',
                           'movet'], 'ЖЗИЙЛФЦЧШ')}
N = {k: c for k, c in zip(['query', 'calcb', 'move'], 'ЩЫЭ')}
GAMMA_S, GAMMA_T, WAIT_T = 'Γ', 'Ғ', 'ϖ'
WALK, LINEDEL = '↦', '⌦'
COUNTING, DELCOUNT, INC, FLUSH, CEND, PEND, PSENT = '⊤', 'ꝁ', '⁺', '⁂', '⊸', '⊷', '⊗'
PRINT = {d: chr(0x2080 + i) for i, d in enumerate(DIG)}    # ₀..₉
READ, EOL = 'R', '⊣'
# one token per digit of an operand: +d / -d
DTOK = {'+': '⁰¹²³⁴⁵⁶⁷⁸⁹', '-': '⓿❶❷❸❹❺❻❼❽❾'}

STATES = ['s0', 's1', 's2', 's3', 's4', 's5', 's6', 's7', 's8', 'NXa+', 'NXa-', 'NXs+', 'NXs-',
          's9', 's10', 's11', 's12', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6<', 'C6>',
          'NY<+', 'NY<-', 'NY>+', 'NY>-', 'T0', 'T+', 'T-']
PHI = {s: chr(0x2160 + i) for i, s in enumerate(STATES)}   # Ⅰ Ⅱ ...

rules = []


def r(lhs, rhs):
    rules.append((lhs, rhs))


def tokens(d, g):
    return DTOK[g][d]


def neg(g):
    return '-' if g == '+' else '+'


# ---------------------------------------------------------------- reader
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
STORE = GAMMA_S + IDLE                      # end of a stored line: walker back + idle controller
t('s4', '-', XSTART, 'NXs-')
t('s8', '-', XSTART, 'NXa-')
t('T0', '-', XSTART, 'T-')
for d in DIG:
    t('s4', d, XSTART + d, 'NXs+')
    t('s8', d, XSTART + d, 'NXa+')
    t('T0', d, XSTART + d, 'T+')
for sg in '+-':
    for d in DIG:
        t('NXa' + sg, d, d, 'NXa' + sg)
        t('NXs' + sg, d, d, 'NXs' + sg)
        t('T' + sg, d, d, 'T' + sg)
    r(PHI['NXa' + sg] + 'i', SX[sg, 'add'] + PHI['C1'])
    r(PHI['NXa' + sg] + EOL, SX[sg, 'add'] + STORE)
    r(PHI['NXs' + sg] + '-', SX[sg, 'sub'] + PHI['s9'])
    r(PHI['T' + sg] + EOL, SX[sg, 'add'] + GAMMA_T)
r(PHI['s12'] + 'i', PHI['C1'])
r(PHI['s12'] + EOL, STORE)
for rel in '<>':
    r(PHI['C6' + rel] + '-', YSTART + PHI['NY' + rel + '-'])
    for d in DIG:
        r(PHI['C6' + rel] + d, YSTART + d + PHI['NY' + rel + '+'])
    for sg in '+-':
        for d in DIG:
            t('NY' + rel + sg, d, d, 'NY' + rel + sg)
        r(PHI['NY' + rel + sg] + EOL, SY[sg, rel] + STORE)
r(READ, ':::')
for c in LS:
    r(c + GAMMA_S, GAMMA_S + c)
r(']' + GAMMA_S, ']' + PHI['s0'] + READ + EOL)
r(PHI['s0'] + EOL, WALK)                    # empty line / EOF: start processing
# the target: added into [] with the deleting emitter
for sg in '+-':
    r(SX[sg, 'add'] + GAMMA_T, BEGIN + EMITD[sg] + WAIT_T)
    for i, d in enumerate(DIG):
        r(d + EMITD[sg], tokens(i, sg) + EMITD[sg])
    r(XSTART + EMITD[sg], 'W')
for rep in REPORT.values():
    r(rep + WAIT_T, PHI['s0'] + READ + EOL)

# ---------------------------------------------------------------- arithmetic
TOKS = DTOK['+'] + DTOK['-'] + 'W'
for tok in [BEGIN, NEGATE, COPY, MOVE, DELETE] + list(TOKS):
    for c in LS:
        r(c + tok, tok + c)
for tok in TOKS:
    r(']' + tok, tok + ']')
    for c in NUMC:
        r(c + tok, tok + c)
r(']' + BEGIN, PTR[0] + ']')                   # the pointer starts after the last column


def norm(x):                                   # -> (carry, digit), digit in -9..9
    return (1, x - 10) if x >= 10 else (-1, x + 10) if x <= -10 else (0, x)


# a digit token at the pointer: add it and the carry to the column on the left, move left
for g in '+-':
    for i in range(10):
        d = i if g == '+' else -i
        for cy, p in PTR.items():
            for v, c in COL.items():
                cy2, v2 = norm(v + d + cy)
                r(c + p + DTOK[g][i], PTR[cy2] + COL[v2])
            cy2, v2 = norm(d + cy)
            r('[' + p + DTOK[g][i], '[' + PTR[cy2] + COL[v2])
# the end token: flush the carry, then V walks to `[` and starts the probe
for cy in (1, -1):
    for v, c in COL.items():
        cy2, v2 = norm(v + cy)
        r(c + PTR[cy] + 'W', PTR[cy2] + 'W' + COL[v2])
    r('[' + PTR[cy] + 'W', '[V' + COL[cy])
r(PTR[0] + 'W', 'V')
for c in NUMC:
    r(c + 'V', 'V' + c)
r('[V', '[Z')
r('[' + COL[0], '[')                           # strip a leading zero column
r(']' + NEGATE, NEGATE + ']')
for v, c in COL.items():
    r(c + NEGATE, NEGATE + COL[-v])
r('[' + NEGATE, '[Z')
# probe: the sign of the first non-zero column
for v, c in COL.items():
    r('Z' + c, c + 'Z' if v == 0 else c + REPORT['+' if v > 0 else '-'])
r('Z]', REPORT['0'] + ']')
for rep in REPORT.values():
    for c in NUMC + ']' + LS:
        r(rep + c, c + rep)
# emitter that keeps the operand
for g in '+-':
    for i, d in enumerate(DIG):
        r(d + EMIT[g], tokens(i, g) + EMIT[g] + USED[i])
    for st in (XSTART, YSTART):
        r(st + EMIT[g], 'W' + st + RESTORE)
for i, d in enumerate(DIG):
    r(RESTORE + USED[i], d + RESTORE)
for s in list(SX.values()) + list(SY.values()):
    r(RESTORE + s, s)

# ---------------------------------------------------------------- commands on the value
# query
for c in LS.replace(XSTART, ''):
    r(c + QUERY, QUERY + c)
r(']' + XSTART + QUERY, ']' + XSTART + REPORT['+'])
r(LEFTEND + XSTART + QUERY, LEFTEND + XSTART + REPORT['-'])
# copy
r(']' + COPY, COPYWALK + '][' + COPYEND)
for c in NUMC:
    r(c + COPYWALK, COPYWALK + c)
r('[' + COPYWALK, '[' + COPIER)
for c in NUMC:
    r(COPIER + c, c + COPIER + CARRY[c])
r(COPIER + ']', CARRYEND + ']')
for cr in list(CARRY.values()) + [CARRYEND]:
    for c in NUMC + '[]' + LS:
        r(cr + c, c + cr)
for c in NUMC:
    r(CARRY[c] + COPYEND, c + COPYEND)
r(CARRYEND + COPYEND, ']' + REPORT['0'])
# move (deposit happens at the controller)
r(']' + MOVE, PICKER + CARRY[']'])
for c in NUMC:
    r(c + PICKER, PICKER + CARRY[c])
r('[' + PICKER, CARRY['['])
# delete
r(']' + DELETE, DELWALK)
for c in NUMC:
    r(c + DELWALK, DELWALK)
r('[' + DELWALK, REPORT['0'])
# compute B: walks left over the Y part to σx
for c in DIG + YSTART + ''.join(SY.values()):
    r(c + CALCB, CALCB + c)
for (sg, form), sx in SX.items():
    if form == 'add':                       # B = t - X
        r(sx + CALCB, BEGIN + EMIT[neg(sg)] + sx)
    else:                                   # B = X - t: negate, then add X
        r(sx + CALCB, NEGATE + sx + NEGWAIT[sg])
        for rep in REPORT.values():
            r(sx + rep + NEGWAIT[sg], BEGIN + EMIT[sg] + sx)
# test the condition: add -Y, keep the sign, add +Y, verdict
for (sg, rel), sy in SY.items():
    r(sy + TEST, BEGIN + EMIT[neg(sg)] + sy + TW1)
    for rs, rep in REPORT.items():
        r(sy + rep + TW1, BEGIN + EMIT[sg] + sy + TW2[rs])
        holds = (rs == '-') if rel == '<' else (rs == '+')
        for rep2 in REPORT.values():
            r(sy + rep2 + TW2[rs], sy + (YES if holds else NO))

# ---------------------------------------------------------------- controllers
P, M, Z0 = REPORT['+'], REPORT['-'], REPORT['0']
for c in LS + NUMC + '[]':
    r(WALK + c, c + WALK)
for sy in SY.values():
    r(sy + WALK + IDLE, sy + QUERY + C['query'])
for sx in SX.values():
    r(sx + WALK + IDLE, sx + QUERY + N['query'])
r(WALK + BOTTOM, COUNTING)
for state in (C['query'], N['query']):
    r(M + state, LINEDEL)
for c in LS.replace(XSTART, ''):
    r(c + LINEDEL, LINEDEL)
r(XSTART + LINEDEL, WALK)


def deposit(state, nxt):
    for c in NUMC + ']':
        r(CARRY[c] + state, state + c)
    r(CARRY['['] + state, nxt + '[')


# with a condition
r(P + C['query'], COPY + C['copy'])
for rep in REPORT.values():
    r(rep + C['copy'], CALCB + C['calcb'])
    r(rep + C['calcb'], TEST + C['testb'])
    r(rep + C['delb'], TEST + C['testt'])
    r(rep + C['delt'], QUERY + C['query'])
r(YES + C['testb'], MOVE + C['moveb'])
r(NO + C['testb'], DELETE + C['delb'])
deposit(C['moveb'], TEST + C['testt'])
r(YES + C['testt'], DELETE + C['delt'])
r(NO + C['testt'], MOVE + C['movet'])
deposit(C['movet'], QUERY + C['query'])
# without
r(P + N['query'], CALCB + N['calcb'])
for rep in REPORT.values():
    r(rep + N['calcb'], MOVE + N['move'])
deposit(N['move'], QUERY + N['query'])

# ---------------------------------------------------------------- count and print
r(']' + COUNTING, DELCOUNT + COUNTING + INC)
for c in NUMC:
    r(c + DELCOUNT, DELCOUNT)
r('[' + DELCOUNT, '')
for i in range(9):
    r(INC + DIG[i], DIG[i + 1])
r(INC + '9', '0' + INC)
r(INC + CEND, '1' + CEND)
r(LEFTEND + COUNTING, COUNTING + FLUSH)
for d in DIG:
    r(FLUSH + d, d + FLUSH)
    r(d + PEND + PSENT, PEND + PRINT[d] + PSENT)
    r(PRINT[d], '~' + d)
r(FLUSH + CEND, PEND + PSENT)
r(COUNTING + PEND + PSENT, '~')

# ---------------------------------------------------------------- emit
seen = set()
for l, _ in rules:
    assert l not in seen, l
    seen.add(l)
for l, rh in rules:
    print(f'{l}::={rh}')
print('::=')
print(LEFTEND + '[]' + PHI['T0'] + READ + EOL + BOTTOM + '0' + CEND)
