# December 10th in FALSE

`solution-part1.f` is the solution, in [FALSE](https://esolangs.org/wiki/FALSE) (Wouter van
Oortmerssen, 1993): a Forth-like stack language whose original compiler was 1024 bytes. Its
commands are single characters: `$ % \ @ ø` (dup, drop, swap, rot, pick), arithmetic and bitwise
operators, `[...]` lambdas run with `!`, `cond[then]?` and `[cond][body]#`, 26 variables `a`–`z`
(`:` store, `;` fetch), and `^ , . "..."` for I/O.

- `solution-part1.f`, `solution-part2.f` — the programs (they read the map on stdin).
- `solution-part1.sh`, `solution-part2.sh [input-file]` — run them on `input.txt` (default) or
  the given file.
- `false.py` — a homemade FALSE interpreter in Python (no FALSE implementation was installed).
  It is iterative, so deep recursion is fine. `python3 false.py [-t] prog.f` (`-t` traces).
- `test-interpreter.py` — unit tests for the interpreter (classic snippets, error cases).
- `reference-part1.py` — Python reference: BFS distances and a min-cost assignment of robots to
  shelters. `--analyze` describes the regions (components, cycles, robots and shelters).
  `--exhaustive` also runs a search over every placement of the robots, with collisions
  forbidden, to check the assignment cost on small regions.
- `gen-part1.py` — random inputs: perfect mazes, optionally cut into strips like the example,
  with several robots competing for shelters in each maze; `crlf`, `nonl` and `cycles` variants,
  `shelters=N` (extra shelters), and `solvable` (redraw a region until part 2 can solve it).
- `test-part1.sh` — examples (also as CRLF and without the final newline), 30 random inputs
  checked against the reference, and the error reports (~1 min).
- `check-exhaustive-part1.sh` — 72 small multi-robot mazes: exhaustive search = assignment =
  FALSE.
- `reference-part2.py` — Python reference for part 2: BFS over the tuple of robot positions
  (`--path` prints each region's shortest sequence and the number of states).
- `examples-part2/`, `test-part2.sh` — the example (also as CRLF and without the final newline),
  42 random inputs checked against the reference (most with several robots and always
  solvable), and the error reports (~1 min).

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

## Part 2

All robots now follow one instruction sequence, and a robot facing a wall stays put. So the
answer is the length of the shortest word that brings every robot onto a shelter *at the same
time*: a BFS over the robots' **joint** state. Robots may also leave a shelter again, as the
middle robot of the example does. The example gives 21, 16 and 34, so 11424.

**One bit per joint state.** Each robot moves only inside its own maze, so it gets that maze's
bounding box: `h_i` rows of `w_i` tiles, `R_i = h_i·w_i` local positions. The joint state
"robot *i* at local position `l_i`, for every *i*" is bit `Σ l_i·D_i` with
`D_i = R_0·…·R_(i-1)`. A whole set of joint states, such as a BFS frontier, is then a single
integer of `R_0·…·R_(k-1)` bits, and one instruction applied to that set is a few big-integer
operations per robot:

```
A = F & J[i][dir]                 states where robot i has a free tile in that direction
F = (F - A) | A·2^(step·D_i)      move them (step ±1 or ±w_i: multiply or divide by a power of 2)
```

It has to be `|`, not `+`: when a robot pressed against a wall is caught up, two states merge.
A BFS level is four such sweeps (U, D, L, R), then `frontier = new & ~visited`. The program
stops when `frontier & goal ≠ 0`, where `goal` is the AND of each robot's shelter mask spread
over the joint space.

**Building the masks.** Per robot: flood-fill its maze, `X = (X | X·2 | X/2 | X·q | X/q) & g`
until it stops changing; find the box; and cut the box's bits out of the global masks
"can move up/down/left/right" (`g & g·q`, `g & g/q`, `g & g·2`, `g & g/2`), the shelters and the
start. Then each local mask `m` is spread into joint space without any loop over states. First
stretch bit `l` to bit `l·D_i`. Then multiply by `2^D_i − 1`, which fills every value of the
lower digits, and by `(2^Dk − 1)/(2^D_(i+1) − 1)`, which repeats the block for every value of
the higher digits.

**Where the tables live.** With *k* robots, 26 variables are not enough, so the per-robot
records stay on the stack: 8 local values from the first pass, then 6 joint values (the four
direction masks, `2^D_i` and `2^(w_i·D_i)`). Nothing else is on the stack while they are in use,
so each one is read with `ø` at a depth worked out from the robot number. The region's stack
is dropped at the end.

The program reports two robots in one maze as an error (the puzzle doesn't say what a
collision does), and also a region that can never be solved. The example takes 0.4 s, and
40 random 7×25 regions with 3 robots each take 1.4 s. The cost follows the size of the joint
space: 2 regions with 5 robots each (10 million reachable states) take 4 minutes, against
53 s for the Python reference.
