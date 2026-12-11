# December 11th in Thue

`solution-part1.t` is the solution, in [Thue](https://esolangs.org/wiki/Thue) (John Colagioia,
2000): a program is a list of string-rewriting rules `lhs::=rhs` plus an initial string; at each
step *any* rule whose left side occurs *anywhere* is applied, until none applies. There are no
variables, numbers or control flow. The only I/O: `lhs::=:::` replaces lhs with one line of input,
and `lhs::=~text` deletes lhs and prints `text`.

The task is to interpret a tiny language with one register: `acc = acc + X` and `acc = X - acc`,
optionally guarded by `if acc < Y` / `if acc > Y`.

- `solution-part1.t` — the Thue program. Input on stdin: the starting value of `acc` on the first
  line, then one instruction per line (an empty line or end of input stops the program).
- `solution-part1.sh [input-file [start-value]]` — runs it on `input.txt` (default) or the given
  file. With `start-value` the file holds only the instructions (e.g. `./solution-part1.sh input.txt
  2026`); without it, the first line of the file is the start value.
- `gen-solution-part1.py` — generates `solution-part1.t` (771 rules, mostly tables: digit
  emission, carries, tokens passing every symbol). The design is documented in its docstring,
  since Thue has no comments.
- `thue.py` — a homemade Thue interpreter in Python (no Thue implementation was installed).
  `-m random` is the classic semantics (random rule, random position); `-m leftmost` (default,
  fast) and `-m rightmost` are deterministic strategies. `-t` traces each step. Output follows
  Laurent Vogel's convention quoted on the wiki: no newline after `~text`; an empty `~` prints one.
  At end of input `:::` reads an empty line.
- `reference-part1.py` — Python reference. `gen-part1.py` — random inputs.
- `solution-part2.t`, `solution-part2.sh [input-file [target]]`, `gen-solution-part2.py` — part 2
  (same input, but the first line, or the `target` argument, is the value acc must end with).
  The script runs it on `thue.c`, compiled on first use.
- `thue.c` — a fast Thue interpreter in C (leftmost strategy only, same conventions as `thue.py`;
  `-v` prints the step count). The real part 2 input takes ~3 billion steps: ~3 min in C.
- `reference-part2.py` — Python reference for part 2, on ranges (`--points [--list]` is the plain
  per-value backwards search, `--brute LO HI` runs every start in a range, `--stats` prints the
  number of ranges after each line). `gen-part2.py` — random programs whose conditions sit near
  the running value, so that lines branch.
- `test-part2.sh` — the example (also CRLF / no final newline / random and rightmost rule order),
  edge cases (no solution, one, several; negatives; a 30-digit value), 14 random programs checked
  against the reference (itself checked by brute force), 5 programs under random/rightmost rule
  order, and the C interpreter on the edge cases and on 200–400-line programs (119 checks, ~3.5 min).
- `test-interpreter.py` — unit tests for the interpreter (parsing, I/O conventions, strategies).
- `test-part1.sh` — the example (also as CRLF / without final newline / with random and
  rightmost rule order), edge cases (zero, negatives, carries across many columns, a 30-digit
  number, boundary comparisons, extra spaces) and 20 random programs checked against the
  reference (73 checks, ~45 s).

## How it works

Since Thue may apply rules in any order, every phase is either a single marker walking along the
string or a queue of tokens that cannot overtake each other. The answer is therefore the same
however the rules are scheduled (the tests run the classic random scheduler too).

- **acc** lives at the left as decimal columns of unary units: `o` = +1, `x` = −1, `,` ends a
  column, e.g. `[ooo,ooooo,oooo,ooooo,]` = 3545. A column never mixes signs and holds ≤ 9 units, so
  the sign of acc is the sign of its first non-empty column (`[o,x,]` = 9 is allowed).
- **Reading**: `R::=:::` pulls the next line in; a one-symbol-per-state transducer walks over it,
  deletes spaces and rewrites it as `⊢ X σx [⊢ Y σy] Γ`: the digits, plus a symbol for sign and
  form (`A B C D`) or sign and relation (`L M G H`), plus the controller `Γ`.
- **Adding a number**: an emitter walks right-to-left over its digits and sends, per digit, that
  many `p` (+1) or `q` (−1) tokens and a shift `S`. The tokens walk left into acc and land on the
  pointer column `;` with carries (`,ooooooooo` + 1 → carry one left, column becomes empty), and
  `S` moves the pointer one column left. A final `W` walks behind any carries to `[`, then a probe
  reports the sign of acc (`α β γ`) back to whatever is waiting.
- **Conditions**: add −Y, read the reported sign, add +Y back (the digits were kept as `⓪…⑨`),
  then keep the line or delete it. `X - acc` negates acc first (a sweep swapping `o`↔`x`), then adds X.
- **Output**: a right-to-left sweep makes every column take the overall sign (borrowing from the
  left), leading empty columns are dropped, and each column is printed with a rule per count
  (`g ooooo, ::=~5`).

The example (`examples-part1/example1-3545.txt`) gives `3545` in ~8,400 rewriting steps.

## Part 2

Now the input number is the value acc must *end* with, and the answer is how many starting values
get there (40 in the example: 412, 415, 416, …, 507).

**Idea: run the program backwards, on ranges.** For a line `acc = g(acc) if C` and the values R
that must come out of it, the values going in are

- `A = R ∩ not-C` — the line was skipped, so the value already was in R and failed the condition;
- `B = g⁻¹(R) ∩ C` — the line ran (`g⁻¹(v) = v − X` or `X − v`), so the value met the condition.

Different outputs come from different inputs and the two cases exclude each other, so nothing is
counted twice: the answer is the total size of the set after the first line. The example goes
1 → 2 → 2 → 4 → 3 → 6 → 6 → 10 → 10 → 20 → 20 → 40 values.

Keeping single values (the first version) explodes on the real input, which has
133,737,155,209,166 solutions: that is why `./solution-part2.sh input.txt 2026` seemed to hang.
So the set is kept as **ranges** `[lo, hi]`. Every A lies on one side of the threshold and every
B on the other, so the only ranges that can touch are one A and one B ending right at the
threshold: at most one merge per line and no sorting. The real input grows to 129,850 ranges, 729,752
range-steps over its 194 lines.

**In Thue** (`gen-solution-part2.py` documents every symbol):

- All lines are read first and stacked newest first, so the string is
  `⟪ count · pending ranges · current line · done ranges · older lines … ⊥`, a range being
  `{[lo][hi]}`.
- When a line wakes up it computes the threshold of its B part in the coordinates of the range
  (`X+Y−1`, `X−Y+1`, `X+Y+1` or `X−Y−1`, depending on the relation and the form).
- Its controller symbol then runs a state machine on the range next to it:
  1. *is there a range?*
  2. *copy it* (with the ends swapped for `X − acc`);
  3. *B on the copy*: compare the end that must be inside with the threshold (delete it if it is outside), compare the
  other end and clamp it if it is outside, then subtract X (or negate and add X);
  4. *A on the original*: the same with Y.

  Each surviving part is carried past the line. A part that touches the threshold goes
  into a slot in the line instead, and once both are there they are merged by deleting their inner
  ends. With no range left, the line deletes itself.
- Numbers are **one symbol per decimal column, a signed digit −9…9** (`[➀➒]` = 10 − 9 = 1), so
  the sign is the sign of the first non-zero column. An operand is sent as one token per digit;
  for an addition each token lands on the pointer with a single rule that also takes the carry
  the pointer holds. A comparison runs the same subtraction without writing anything, and the pointer
  only remembers the sign so far, so it leaves the number unchanged.
- At the end every range adds `hi − lo + 1` to the count, which is normalised to digits 0…9 and
  printed.

**Performance.** The example takes 60,000 steps (0.1 s in `thue.py`). The real input needs ~3e9
steps, which is where `thue.c` comes in: a gap buffer of code points with the gap at the scan
position, and a trie of left-hand sides in a hash table. That gives ~15 M steps/s, about 3 minutes.
