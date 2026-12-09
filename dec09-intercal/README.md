# December 9th in INTERCAL

`solution-part1.i` is the solution, in [INTERCAL](https://esolangs.org/wiki/INTERCAL) (Don Woods
and James Lyon, 1972, "Compiler Language With No Pronounceable Acronym"): no `if`, no `goto`, no
arithmetic, 16-bit (`.1`) and 32-bit (`:1`) variables, arrays (`,1`), and five operators: mingle
`$` (interleave the bits of two numbers), select `~` (pick the bits under a mask and pack them),
and the unary `&` `V` `?` (AND / OR / XOR of each bit with its neighbour). Control flow is
`DO (label) NEXT` (push a return address and jump), `RESUME n` (pop n addresses and return to the
last one) and `FORGET n`. Statements start with `DO` or `PLEASE`, and the compiler rejects a
program that is not polite enough (under 1/5 `PLEASE`) or too polite (over 1/3).

- `solution-part1.i` — the program.
- `solution-part1.sh [input-file]` — runs it on `input.txt` (default) or the given file; the
  program itself reads stdin.
- `intercal.py` — a homemade INTERCAL interpreter in Python (no INTERCAL compiler was installed).
  INTERCAL-72 statements plus `COME FROM`, with C-INTERCAL rules for character I/O, politeness,
  the NEXT stack (80 entries) and error codes. `python3 intercal.py [-t] prog.i [lib.i...]`
- `reference-part1.py < input` — Python reference (`--grid` also prints the resolved board).
- `reference-part2.py < input` — part 2, in Python only for now (no INTERCAL version yet):
  `--grid` also prints the solved board, statistics go to stderr. See [Part 2](#part-2).
- `examples-part2/` — the part 2 examples, expected answer after the last `-` in the name.
- `gen-part1.py HEIGHT WIDTH SEED [DAMAGE%] [crlf|nonl|chaos]` — random boards: 2×2 loops
  merged at random (every trace has exactly two connections) with damaged tiles, or `chaos`
  boards of random characters that may contradict themselves.
- `test-part1.sh` — the examples in `examples-part1/` (also with CRLF and without the final
  newline) and 80 random boards against the reference (~2 min).
- `test-interpreter.py path/to/syslib.i` — checks the interpreter by running the C-INTERCAL
  system library (add, subtract, multiply, divide, 16 and 32 bits, 449 checks) against Python.
  syslib.i is GPL and is not included here; it is `pit/lib/syslib.i` in the C-INTERCAL sources.

Run:

```sh
./solution-part1.sh                        # part 1 in INTERCAL, ~10 s for a 140×140 board
./test-part1.sh
./reference-part2.py < input.txt           # part 2 (Python), well under a second
./reference-part2.py --grid < input.txt    # part 2, also printing the solved board
```

## Part 2

All traces must form one single circuit. The program models the connections between
neighbouring tiles instead of the tiles: each connection is on, off or unknown, and a tile's
shape follows from its four connections.

1. **Rules**, through a work queue so a change only re-checks the tiles it touches:
   - a tile with 2 connections on has the others off; a tile with only 2 connections that are
     not off has both on;
   - no early loop: a connection that would join the two ends of the same path piece is off,
     unless it is the very last one. `partner[end]` holds the other end of each piece, so this
     costs a few lookups.
2. **Probing**: a connection whose one value leads to a contradiction gets the other value.
3. **Search** (depth-first, with an undo log) for anything still undecided, checking that every
   tile can still reach the others. It keeps going after the first solution, to make sure the
   answer is unique.

On the real input (140×140, 67% damaged) the rules alone decide all 36,631 connections in
0.01 s: probing and search never make a guess, and there is exactly one solution. Random boards
with heavy damage are different: they have many solutions and the search can take minutes, but
a puzzle with a single answer is much more constrained.

The INTERCAL version is still to be written. It only needs the rules: the part 1 machinery
(reading, the bordered grid, the `+1`/`-1` tables, the decimal printing) plus the `partner`
table.

## The program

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
