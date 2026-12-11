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
