# December 9th in INTERCAL

`solution-part1.i` and `solution-part2.i` are the solutions, in [INTERCAL](https://esolangs.org/wiki/INTERCAL) (Don Woods
and James Lyon, 1972, "Compiler Language With No Pronounceable Acronym"): no `if`, no `goto`, no
arithmetic, 16-bit (`.1`) and 32-bit (`:1`) variables, arrays (`,1`), and five operators: mingle
`$` (interleave the bits of two numbers), select `~` (pick the bits under a mask and pack them),
and the unary `&` `V` `?` (AND / OR / XOR of each bit with its neighbour). Control flow is
`DO (label) NEXT` (push a return address and jump), `RESUME n` (pop n addresses and return to the
last one) and `FORGET n`. Statements start with `DO` or `PLEASE`, and the compiler rejects a
program that is not polite enough (under 1/5 `PLEASE`) or too polite (over 1/3).

- `solution-part1.i`, `solution-part2.i` — the programs.
- `solution-part1.sh`, `solution-part2.sh [input-file]` — run them on `input.txt` (default) or
  the given file; the programs themselves read stdin.
- `intercal.py` — a homemade INTERCAL interpreter in Python (no INTERCAL compiler was installed).
  INTERCAL-72 statements plus `COME FROM`, with C-INTERCAL rules for character I/O, politeness,
  the NEXT stack (80 entries) and error codes. `python3 intercal.py [-t] prog.i [lib.i...]`
- `reference-part1.py < input` — Python reference (`--grid` also prints the resolved board).
- `reference-part2.py < input` — Python reference for part 2: the same rules, plus probing and
  a search with a uniqueness check (see [Part 2](#part-2)). `--grid` also prints the solved
  board, `--rules-only` stops after the rules like the INTERCAL program; statistics on stderr.
- `examples-part2/` — the part 2 examples, expected answer after the last `-` in the name.
- `gen-part1.py HEIGHT WIDTH SEED [DAMAGE%] [crlf|nonl|chaos|single]` — random boards: 2×2
  loops merged at random (every trace has exactly two connections) with damaged tiles, `chaos`
  boards of random characters that may contradict themselves, or `single` boards where all the
  loops are merged into one circuit (part 2).
- `test-part1.sh` — the examples in `examples-part1/` (also with CRLF and without the final
  newline) and 80 random boards against the reference (~2 min).
- `test-part2.sh` — the part 2 examples (same variants), a 3×3 square and about 30 random
  single-circuit boards up to 40×40, against `reference-part2.py --rules-only` (~1 min).
- `test-interpreter.py path/to/syslib.i` — checks the interpreter by running the C-INTERCAL
  system library (add, subtract, multiply, divide, 16 and 32 bits, 449 checks) against Python.
  syslib.i is GPL and is not included here; it is `pit/lib/syslib.i` in the C-INTERCAL sources.

Run:

```sh
./solution-part1.sh          # part 1, ~10 s for a 140×140 board
./solution-part2.sh          # part 2, ~22 s for a 140×140 board
./test-part1.sh
./test-part2.sh
./reference-part2.py --grid < input.txt    # Python cross-check, also printing the solved board
```

## Part 2

All traces must form one single circuit. Both programs model the connections between
neighbouring tiles instead of the tiles: each connection is on, off or unknown, and a tile's
shape follows from its four connections. Two rules decide them:

- **two per tile:** a tile with 2 connections on has the others off; a tile with only 2
  connections that are not off has both on;
- **no early loop:** a connection joining the two ends of the same path piece is off, unless it
  is the very last one. `partner` holds the other end of each piece, so this costs a few lookups
  each time a connection is turned on.

On the real input (140×140, 67% damaged) these rules alone decide every connection, and the
Python reference confirms with a search that there is exactly one solution.

`solution-part2.i` reuses part 1 for reading, the bordered grid, the `+1`/`-1` tables and the
sums and decimal printing. What changes:

- **Connections.** `,24 SUB r c` is the connection right of tile `r c`, `,25 SUB r c` the one
  below: 0 off, 1 unknown, 3 on. So the border and the obstructions are off without being set.
- **Start.** While the grid is filled, each connection gets what its two tiles say about it
  (`,32 SUB side code`: off if either says off, on if one says on). A second pass then joins the
  path pieces for every connection that is on. It has to wait until all connections exist:
  turning one off before it is created would be undone when it is created.
- **The rules, without comparisons.** A tile's four connections mingled together,
  `'"up$right"$"down$left"'`, give 8 bits: `~#240` selects those that are on, `~#15` those not
  off, and `x~x` is 2^count − 1, so "exactly two" is "equals 3". Two tables built at start-up
  from that say, for each of the 256 values, "turn the unknowns off" (`,28`) or "turn them on"
  (`,29`). Turning an unknown off needs no test either: `'x$x'` with `x = value~#2` maps 1 to 0
  and keeps 3.
- **Turning a connection on** is routine `(800)`: it sets the connection, joins the two pieces
  in `,26`/`,27` (row and column of the other end), and if the two new ends are neighbours and
  more than one connection is still missing, turns the connection between them off.
- Row-major passes repeat until one changes nothing; the shape of each tile is read from its
  connections for the sum (`,3` is the print time by connections).

The Python reference adds two steps the real input does not need, for boards the rules cannot
finish: **probing** (a connection whose one value leads to a contradiction gets the other) and a
**depth-first search** with an undo log, checking that every tile can still reach the others and
looking for a second solution. On random heavily damaged boards (many solutions) that search
can take minutes; a puzzle with a single answer is much more constrained.

## The program (part 1)

INTERCAL has no comparison and no addition, so almost everything is a table lookup:

- **Tiles** are numbered by their connections (up 1, right 2, down 4, left 8, so `F` is 6),
  obstructions are 0 and damaged tiles 16. A table indexed by a tile number uses the subscript
  `'code$#1'` (code mingled with 1, never 0: INTERCAL arrays start at 1).
- **Side states.** `,4 SUB side neighbour` says what a neighbour imposes on one side of a tile:
  1 cannot connect, 2 must connect, 3 unknown (the neighbour is damaged too).
- **Shape table.** `,6 SUB up right down left` counts how many of the six shapes fit those four
  side states, and `,7` remembers one of them. It is built at start-up: each shape fits 16
  combinations (each side either unknown or what the shape needs).
- **Resolving.** Row-major passes over the board (stored with a border of obstructions). A
  damaged tile becomes `,7` of its four side states when `,6` is 1. Passes repeat until one
  changes nothing (about 15 passes on a 140×140 board).
- **Counting.** `i+1` and `i-1` come from tables too (`,13`, `,14`), built once with the only
  real addition routine, `(500)`: XOR for the sum, AND shifted left for the carry, repeated
  until there is no carry.
- **The sum** can exceed 32 bits (about 6·10⁹ for a 140×140 board), so the program computes
  `a = Σ time·(1+row)` and `b = Σ time·column` separately, prints both in decimal, and adds
  `a` and `b` followed by three zeros digit by digit. `a` uses running totals from the bottom
  row up (`t += row total; a += t`), so there is no multiplication. 32-bit numbers are kept as
  two 16-bit halves, the odd bits and the even bits, which is what mingle and select make easy.
  Division by 10 is long division, one bit at a time.
- **Input and output** go through C-INTERCAL's "Turing tape": `WRITE IN` of a one-element array
  gives the difference between this character and the previous one (256 at end of input), and
  `READ OUT` prints `bit-reverse(previous − value)`. So the program adds to decode each
  character and reverses bits to print each digit.

An `if` is written with the `RESUME .5` trick, `.5` being 1 or 2:

```intercal
	DO .6 <- '?.30$#16'~'#0$#65535'          .6 = .30 XOR 16
	DO .5 <- '?"'.6~.6'~#1"$#1'~#3           .5 = 1 if .6 is 0, else 2
	DO (159) NEXT
	...                                       carries on here
(159)	DO (9) NEXT
	...                                       only when .5 = 1 (the tile is damaged)
	PLEASE DO RESUME #1
(9)	DO RESUME .5
```

`(9)` returns one level (into the block after `(159)`) or two (past the whole block). A loop
jumps back with `DO (label) NEXT` to a `FORGET #1` that drops the return address it just
pushed.

## Limits

The board can have at most 65535 tiles (the buffer is a 16-bit array, so about 255×255) and
must not contain the NUL character. Within that limit `a` and `b` always fit in 32 bits.

## The interpreter

`intercal.py` removes whitespace (INTERCAL ignores it) and splits statements at `DO`, `PLEASE`
and `(label)`. That makes `READ OUT` (which contains `DO`) and `ABSTAIN FROM (label)` followed
by a `DO` special cases. A statement that cannot be parsed is a comment and an error if it is
ever executed, so comments are `PLEASE NOTE ...` (`PLEASE NOT` + text) written in lowercase,
because an uppercase `DO` anywhere in them would start a new statement. Expressions are compiled
to Python closures. The character I/O formulas come from C-INTERCAL's runtime (`cesspool.c`).
