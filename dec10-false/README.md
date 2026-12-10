# December 10th in FALSE

`solution-part1.f` is the solution, in [FALSE](https://esolangs.org/wiki/FALSE) (Wouter van
Oortmerssen, 1993): a Forth-like stack language whose original compiler was 1024 bytes. Its
commands are single characters: `$ % \ @ ø` (dup, drop, swap, rot, pick), arithmetic and bitwise
operators, `[...]` lambdas run with `!`, `cond[then]?` and `[cond][body]#`, 26 variables `a`–`z`
(`:` store, `;` fetch), and `^ , . "..."` for I/O.

- `solution-part1.f` — the program (reads the map on stdin).
- `solution-part1.sh [input-file]` — runs it on `input.txt` (default) or the given file.
- `false.py` — a homemade FALSE interpreter in Python (no FALSE implementation was installed).
  It is iterative, so deep recursion is fine. `python3 false.py [-t] prog.f` (`-t` traces).
- `test-interpreter.py` — unit tests for the interpreter (classic snippets, error cases).
- `reference-part1.py` — Python reference: BFS distances and a min-cost assignment of robots to
  shelters. `--analyze` describes the regions (components, cycles, robots and shelters).
  `--exhaustive` also runs a search over every placement of the robots, with collisions
  forbidden, to check the assignment cost on small regions.
- `gen-part1.py` — random inputs: perfect mazes, optionally cut into strips like the example,
  with several robots competing for shelters in each maze; `crlf`, `nonl` and `cycles` variants.
- `test-part1.sh` — examples (also as CRLF and without the final newline), 30 random inputs
  checked against the reference, and the error reports (~1 min).
- `check-exhaustive-part1.sh` — 72 small multi-robot mazes: exhaustive search = assignment =
  FALSE.

## Part 1

**Dialect.** The FALSE spec gives 32-bit cells, but the answer is a product over the regions
and soon needs more than 32 bits, so this uses the unbounded-integer dialect (the wiki mentions
such dialects, and its Python interpreter uses Python ints). Nothing else is non-standard.

**Memory.** FALSE has no arrays: 26 variables, and a stack that can be read deep down (`ø`) but
never written below the top. So each region is held in three big integers, one bit per tile:
`g` (tiles robots can walk on), `r` (robots) and `s` (shelters). The program refers to a tile by
its bit `P = 2^(row·stride + col)`, where the stride is the first row's length + 1. The
neighbours are then `P*2`, `P/2`, `P*q` and `P/q` with `q = 2^stride`, and a test is `P g;& 0=~`.

**Method.** Robots are interchangeable, so the minimum is a min-cost assignment of robots to
shelters by shortest path. The run that brings every robot home in that many moves exists even
with collisions: a robot that is blocked hands its route to the robot in its way. The exhaustive
check confirms this. Every maze here is a tree, and on a tree the assignment cost has a closed
form: each edge is crossed exactly |robots − shelters| times, counting the robots and shelters
on the far side of the edge. So one recursive depth-first search per component does it all:

```
x: ( parent P bal N -- parent P bal' )   visit neighbour N: skip the parent and walls,
                                           flag a cycle if N is already visited, else recurse
d: ( parent P -- bal )                     mark P visited; bal = robot? - shelter?;
                                           visit the 4 neighbours; t += |bal|
```

`f` runs `d` from each robot or shelter not yet visited and multiplies `t` into the product.
If a maze has a cycle, or a component's robots and shelters don't pair up, the program prints an
error instead of a wrong number. Parsing is one loop over `^`: it ignores `\r`, treats a blank
line as the end of a region, and treats EOF as a newline. Regions are assumed rectangular, with
no row longer than the first.

The example gives 48384. On a 141×141 maze, or on 200 regions of 13×25, it takes ~3.5 s.
