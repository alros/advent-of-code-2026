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
- `reference-part2.py` — Python reference for part 2 (`--list` prints the starting values,
  `--brute LO HI` counts by running every start in a range instead). `gen-part2.py` — random
  programs whose conditions sit near the running value, so that lines branch.
- `test-part2.sh` — the example (also CRLF / no final newline / random and rightmost rule order),
  edge cases (no solution, one, several; negatives; a 30-digit value), 14 random programs checked
  against the reference (itself checked by brute force), and 5 programs under random/rightmost
  rule order (95 checks, ~1 min).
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

**Idea: run the program backwards.** For a line and a value `t` that must come out of it, the
value going in is either `t` itself (the line was skipped: it has a condition and `t` fails it)
or `B = t − X` / `X − t` (the line ran: `B` must meet the condition). So each line at most
doubles the set of candidates. Different outputs come from different inputs and the two
branches exclude each other, so there are no duplicates: the answer is the size of the set
after the first line (the example goes 1 → 2 → 2 → 4 → 3 → 6 → 6 → 10 → 10 → 20 → 20 → 40).

**In Thue** (`gen-solution-part2.py` documents every symbol):

- All lines are read first and stacked newest first, so the string is
  `⟪ pending values · current line · done values · older lines … ⊥ counter`.
- Each line has a controller symbol at its end that runs a little state machine for the value
  next to it: *is there a value?* → *copy it* → *compute B on the copy* (add −X, or negate and
  add X) → *test the condition* (add −Y, read the sign, add +Y back) → *move it past the line or
  delete it* → *test the condition on the original* → *move or delete it* → again. With no value
  left, the line deletes itself and the values become pending for the next line.
- Values are stored more compactly than in part 1: **one symbol per decimal column, a signed
  digit −9…9** (`[➀➒]` = 10 − 9 = 1). The sign is still the sign of the first non-zero column,
  and an operand digit lands on the pointer with a single rule that also takes the carry the
  pointer holds and moves it on.
- At the end, values are deleted one by one into a decimal counter kept least significant digit
  first, so carries and increments both travel right and never block each other.

**Performance.** The first working version had one token per unit and part 1's unary columns:
the 50-line test took 2.4 M steps. One token per digit plus signed-digit columns cut the steps
~3×, and a trie of left-hand sides in `thue.py` (instead of one big regex alternation, then
first-character buckets) made each step much cheaper. The example takes 0.07 s; random 1,000-line programs with
~250 solutions take ~3 min.

