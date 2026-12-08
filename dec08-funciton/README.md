# December 8th in Funciton

`solution-part1.fnc` and `solution-part2.fnc` are the solutions, in [Funciton](https://esolangs.org/wiki/Funciton): a
language whose programs are drawn with box-drawing characters and look a bit like circuit
diagrams. Its only datatype is the arbitrary-size integer (strings are integers too, 21 bits per
character), and it has six built-in operations (NAND, less-than, shift-left, stdin, function call
and lambda); everything else (addition, string length, substrings…) comes from a standard library
that is itself written in Funciton.

- `solution-part1.fnc` — the program: 4 boxes of "code" (`φ` parses a `Label: value` line, `σ` is
  one loop, `ω` loops until the text is long enough, then the main program).
- `solution-part2.fnc` — part 2: 7 boxes (`φ` again, `ι`/`√` integer square root, `μ` one step
  back, `ρ` position → seed position, `π` the password, then the main program).
- `solution-part1.sh` / `solution-part2.sh [input-file]` — run them on `input.txt` (default) or
  the given file; the programs themselves read stdin.
- `funciton.py` — a homemade Funciton interpreter in Python: a port of the parser and the
  evaluation rules of the [official C# interpreter](https://codeberg.org/Timwi/Funciton) (lazy,
  NAND short-circuits on its first operand, lambdas are closures identified by integers).
  `python3 funciton.py [-s<string>|-i<int>] files-or-dirs...`
- `lib/` — the official standard library (FncLib, MIT licence, `lib/LICENCE.md`), copied unchanged
  from codeberg.org/Timwi/Funciton at commit `7a0597c`.
- `reference-part1.py < input`, `reference-part2.py < input` — Python references
  (`reference-part2.py --check` compares its shortcut with the brute-force text).
- `gen-part1.py MAXSTART SEED [crlf|nonl]` — random puzzles (used by both tests).
- `test-part1.sh` — the examples in `examples-part1/` (also with CRLF and without the trailing
  newline) and 36 random puzzles, against the reference (~2 min).
- `test-part2.sh` — the same for part 2: `examples-part2/` and 9 random puzzles (~5 min).

Run:

```sh
./solution-part1.sh          # ~8 s
./solution-part2.sh          # ~30 s
./test-part1.sh
./test-part2.sh
```

## The program (part 1)

```
seed, start, length = the three fields of stdin           (φ, three times, and ◁ to parse the numbers)
text = ω(seed, 1, (start − 1) + length)
print ʃ(text, start − 1, length)

ω(s, n, need) = ℓ(s) < need ? ω(σ(s, n), n + 1, need) : s
σ(s, n)       = s ‼ ⮌(ʃ(s, n − 1, n))                     (append the reversed n letters from the nth)
```

`ʃ` substring, `‼` concatenation, `⮌` reverse, `ℓ` length, `ǂ` split and `◁` parse come from the
library. This is `ω`, the loop: `?` is the conditional (it only evaluates the branch it returns,
which stops the recursion) and the `·` box is a "cross-nop", a library function whose only job is
to let two wires cross.

```
                       ┌────────────────┐
                       │╓───╖           │
                       └╢ ω ╟─┐         │
                        ╙─┬─╜ │         │
            ┌─────────────┘   │         │
            │       ┌───╖     │         │
            │    ┌──┤ ♯ ╟─────┴┐        │
            │    │  ╘═══╝      │        │
            │  ┌─┴─╖    ┌───╖  │        │
           ┌┴──┤ · ╟────┤ σ ╟──┘        │
           │   ╘═╤═╝    ╘═╤═╝           │
           │     │      ┌─┴─╖           │ ┌───╖
           │     └──────┤ ω ╟───────────┴─┤ < ╟─┐
           │            ╘═╤═╝             ╘═╤═╝ │
           │            ┌─┴─╖               │   │
          ┌┴────────────┤ ? ╟───────────────┘ ┌─┴─╖
          │             ╘═╤═╝                 │ ℓ ║
          │               │                   ╘═╤═╝
          │                                     │
          └─────────────────────────────────────┘
```

## The program (part 2)

With 100000000000000 added to the start, the text cannot be built: it would need about 14
million loops and 10¹⁴ characters. Each password letter is instead traced back to the seed.
Position `p` past the seed (offset `m = p − L`, with `L` the seed length) was added by the loop
`N = (1 + √(8m + 1)) ÷ 2`, whose block starts at offset `T = N(N − 1) ÷ 2` and is the reversed
copy of positions `N − 1 … 2N − 2`. The position therefore becomes `2N − 2 − (m − T)`, which is
much smaller (about √(2p)). Repeat until it falls inside the seed; that takes at most 7 steps.

```
start, length = fields 2 and 3 of stdin
print π(start + 100000000000000 − 1, length)

π(pos, len) = len ? seed[ρ(pos)] ‼ π(pos + 1, len − 1) : 0
ρ(p)        = L > p ? p : ρ(μ(p − L))                    (seed and L re-read from stdin)
μ(m)        = (N + N) + N(N − 1) ÷ 2 + (¬m − 1)          (¬m − 1 = −m − 2)
√(n)        = ι(n, n)
ι(n, x)     = y < x ? ι(n, y) : x,   y = (x + n ÷ x) ÷ 2  (Newton)
```

The library has no square root, so `ι` is Newton's method. The stdin box can be used inside any
function, so `ρ` and `π` read the seed themselves instead of passing it around. This is `ρ`: `>`
takes its first operand on the right, and the two `φ … ℓ` columns are the seed length, read once
for the comparison and once for `p − L`:

```
  ╔═══╗       ╓───╖           ╔═══╗
  ║   ║       ║ ρ ║           ║   ║
  ╚═╤═╝       ╙─┬─╜           ╚═╤═╝
  ┌─┴─╖         │             ┌─┴─╖
  │ φ ╟─┐  ┌────┴┐            │ φ ╟─┐
  ╘═╤═╝ ├─┐│     │            ╘═╤═╝ ├─┐
  ┌─┴─╖ └─┘│    ┌┴────┐       ┌─┴─╖ └─┘
  │ ℓ ║    │    │     │       │ ℓ ║
  ╘═╤═╝    │    │     │       ╘═╤═╝
  ┌─┴─╖    │    │     │         │
  │ − ║    │    │     │         │
  ╘═╤═╝    │    │     │         │
    │      │    │     │         │
    │ ┌───╖│    │     │         │
    └─┤ + ╟┘    │     │         │
      ╘═╤═╝     │     │         │
      ┌─┴─╖     │     │ ┌───╖   │
      │ μ ║     │     └─┤ > ╟───┘
      ╘═╤═╝     │       ╘═╤═╝
      ┌─┴─╖     │         │
      │ ρ ║     │         │
      ╘═╤═╝     │         │
        │     ┌─┴─╖       │
        └─────┤ ? ╟───────┘
              ╘═╤═╝
                │
```

A NOT gate is a NAND whose two inputs are the same wire. A splitter feeds its two outputs into a
NAND: `┌┴┐` over `└┬┘`. `μ` uses one for `¬m`, and `ι` uses one to turn `y < x` into `y ≥ x`.

## Drawing pitfalls

Things that are easy to get wrong when drawing Funciton:

- A call box can be rotated freely; its double-lined corner is decoration. What matters is the
  clockwise order of its connectors, which must match the declaration. A call whose output points
  down is the declaration turned by 180°, so what leaves the declaration on the right enters the
  call on the left.
- A wire can only split at a T whose stem is the incoming wire (e.g. `┴` for a wire coming from
  above). If the incoming wire hits the bar of the T instead, that T is a NAND.
- Every connector of a call must be wired. Unused outputs go into a "Starkov construct", a NAND
  fed by its own output (`├─┐` over `└─┘`).

## The interpreter

No Funciton interpreter was installed. The official one (C#) builds with the local .NET SDK, but
running the downloaded binary was not allowed, so `funciton.py` ports its parser (box detection,
edge tracing, edge-direction deduction, private functions) and its evaluation rules. Checked
against: all 203 library functions parse; arithmetic, comparisons, strings, lists, lazy sequences
and lambdas give the expected values (e.g. `+`, `×`, `<<`, `<`… on random negative and positive
numbers); the upstream example programs *Hello, World!*, *99 bottles of beer* and *digital root*
print the right output.

The upstream *brainfuck interpreter* example does not terminate: it shifts the list `1` with `‹`,
and the current library's `‹` loops forever on `0` and `1` (the esolangs page now says that 1 is
not a valid list). It looks like the example predates the current list encoding, but this could
not be confirmed against the official interpreter.
