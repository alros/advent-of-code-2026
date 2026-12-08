# December 8th in Funciton

`solution-part1.fnc` is the solution, in [Funciton](https://esolangs.org/wiki/Funciton): a
language whose programs are drawn with box-drawing characters and look a bit like circuit
diagrams. Its only datatype is the arbitrary-size integer (strings are integers too, 21 bits per
character), and it has six built-in operations (NAND, less-than, shift-left, stdin, function call
and lambda); everything else (addition, string length, substrings…) comes from a standard library
that is itself written in Funciton.

- `solution-part1.fnc` — the program: 4 boxes of "code" (`φ` parses a `Label: value` line, `σ` is
  one loop, `ω` loops until the text is long enough, then the main program).
- `solution-part1.sh [input-file]` — runs it on `input.txt` (default) or the given file; the
  program itself reads stdin.
- `funciton.py` — a homemade Funciton interpreter in Python: a port of the parser and the
  evaluation rules of the [official C# interpreter](https://codeberg.org/Timwi/Funciton) (lazy,
  NAND short-circuits on its first operand, lambdas are closures identified by integers).
  `python3 funciton.py [-s<string>|-i<int>] files-or-dirs...`
- `lib/` — the official standard library (FncLib, MIT licence, `lib/LICENCE.md`), copied unchanged
  from codeberg.org/Timwi/Funciton at commit `7a0597c`.
- `reference-part1.py < input` — Python reference.
- `gen-part1.py MAXSTART SEED [crlf|nonl]` — random puzzles.
- `test-part1.sh` — the examples in `examples-part1/` (also with CRLF and without the trailing
  newline) and 36 random puzzles, against the reference (~2 min).

Run:

```sh
./solution-part1.sh          # ~8 s
./test-part1.sh
```

## The program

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
