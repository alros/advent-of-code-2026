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
- `reference-part2.py` — Python reference for part 2: BFS over the tuple of robot positions,
  pruned by the pair bound (`--plain`: unpruned; `--path`: print each region's sequence).
- `examples-part2/`, `test-part2.sh` — the example (also as CRLF and without the final newline),
  45 random solvable inputs with up to 4 robots per region checked against the reference, and
  the error reports. Every case runs twice: as is, and with the breadth-first threshold set to 0
  so that every region of 3+ robots takes the IDA* path.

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

All robots of a region now follow one instruction sequence, and a robot facing a wall stays put.
So the answer is the length of the shortest word that brings every robot onto a shelter *at
the same time*: a shortest path in the graph of the robots' **joint** state. Robots may also
leave a shelter again, as the middle robot of the example does. The example gives 21, 16 and
34, so 11424. Each region is split into separate tree mazes with one robot and one shelter
each, so robots never meet.

**Why plain BFS is not enough.** The joint space is the product of the maze sizes. That is
17¹² ≈ 6·10¹⁴ for the 12-robot region of the input, where the states reached from the start
almost double at every step (53 million by step 22).

**Lower bound from pairs.** For every pair of robots, compute the exact answer for just those
two, from every pair of positions: a backward BFS from the goal over at most 31² pair states. A
sequence that solves all robots solves every pair, so `h = max over pairs` never overestimates,
and it is tight: 25/27, 18/23, 29/36, 92/94 and 521/521 (bound/answer) on the input.

**The program is a hybrid.**

- *Few robots* (at most 2, or a joint space of at most 2²⁴ bits; the example and input regions
  0, 3, 4): breadth-first search a whole level at a time on bits. Every robot gets a box of the
  same size (`R = u·w` local positions). The joint state "robot *i* at `l_i`" is bit
  `Σ l_i·R^i`, so a set of states is one integer, and an instruction is, per robot,
  `A = F & J_i;  F = (F − A) | A·2^(step·R^i)`. It is `|`, not `+`: two states merge when a
  robot pressed against a wall is caught up. Each local mask is spread into joint space
  without a loop over states: stretch bit `l` to bit `l·R^i`, then multiply by `2^(R^i) − 1`
  (every value of the lower digits) and by `(2^(R^k) − 1)/(2^(R^(i+1)) − 1)` (the higher ones).
- *Many robots* (input regions 1 and 2): **IDA\***, a depth-first search with a budget `B`,
  cut wherever `depth + h > B`, with `B = 0, 1, 2, …` until a solution appears.
  - The pair answers live on bits too. A pair's states are the `R²` bits `l_i + R·l_j`, and the
    backward search uses the preimage of a move, `((X op M) & C) | (X & ~C)`. It keeps the
    balls `Ball(r)` (pair states at most `r` steps from done) for `r = 0..L`, where `L` is the
    largest radius at which any pair's ball stops growing.
  - The search carries `P_i = 2^l_i` and `S_i = 2^(R·l_i)` for each robot, so the bit of pair
    (i, j) is `P_i·S_j`. A state at depth `d` survives iff every pair's bit lies in
    `Ball(min(B − d, L))`, one AND per pair. A move is a multiply or divide, if the robot's
    can-move mask allows it. Moves that change nothing are skipped.
  - With *k* robots, 26 variables are not enough, so everything lives on the stack. Bottom to
    top: 6 local masks per robot, 3 constants, 10 pair-ready masks per robot, `L+1` balls per
    pair, then per search level the state (`P_i S_i` for every robot) and the direction counter.
    Variable `a` tracks the stack height, and every entry is read with `ø` at a computed depth.
    The recursion keeps nothing else on the stack.

The program reports two robots in one maze as an error (the puzzle doesn't say what a
collision does), and also a region the breadth-first path can never solve.

On the input it takes ~2 minutes: 3 s, 16 s, 61 s (5 robots, ~146k IDA\* nodes), 19 s and 30 s
per region. `reference-part2.py` (the same pair bound, with a pruned BFS) takes 1.4 s.
