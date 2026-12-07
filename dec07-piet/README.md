# December 7th in Piet

![solution](solution-part1.png)

- `solution-part1.png` — the solution, in [Piet](https://www.dangermouse.net/esoteric/piet.html):
  a 545×479 bitmap (codel size 1), 5839 Piet instructions.
- `solution-part1.pal` — the readable source it is compiled from (a tiny structured language, see below).
- `pietc.py` — a homemade compiler `.pal` → Piet `.png` (stdlib only, it writes the PNG itself).
- `piet.py` — a homemade Piet interpreter (no interpreter was installed locally), npiet semantics,
  unbounded integers; `--trace`, `--steps`, `--codel N`.
- `reference-part1.py` — Python reference (recursive resolution with memoisation).
- `gen-part1.py` — random puzzles: acyclic, shuffled, long dependency chains, negative coordinates.
- `profile-part1.txt` — a random 300-line puzzle used for profile-guided block numbering.
- `test-part1.sh` — the examples in `examples-part1/` (answer after the last `-` in the file name,
  with CRLF and no-trailing-newline variants) and 21 random puzzles (1 … 400 lines) against the
  reference. It also fails if `solution-part1.png` is stale.

Run:

```sh
python3 piet.py solution-part1.png < input.txt
./test-part1.sh
# after editing the source:
python3 pietc.py --profile profile-part1.txt solution-part1.pal solution-part1.png
# debug the compiled stack code without the image:
python3 pietc.py --sim solution-part1.pal < input.txt
```

## Part 2

Same puzzle, but the node to find is `X` instead of `SHOVEL`. `solution-part2.pal` differs from part 1
only in the key it looks up (`key = "X"`, hashed at compile time), so `solution-part2.png` has the same
shape with different colours. The `*-part2` files mirror part 1; the part 2 examples add the decoy node
`XX` to check that `X` is matched exactly, not as a prefix.

```sh
python3 piet.py solution-part2.png < input.txt
./test-part2.sh
python3 pietc.py --profile profile-part2.txt solution-part2.pal solution-part2.png
```

### Troubleshooting part 2: the map

On the real input `X` cannot be located: `X is -84,-101 from DNNBJ`, `DNNBJ is +461,-75 from HPNC`,
and `HPNC` is never defined (283 of the 920 names are only referenced). The solutions now say so
(`cannot locate X: it depends on the undefined node HPNC`) instead of printing garbage. Also,
191 names are defined by more than one line.

`plot-part2.png` (also Piet, compiled from `plot-part2.pal`) prints a 1:1 text map of every node
that can be located, applying the rules in both directions (`A = B - d`, `B = 2C - A`, …) and
merging all definitions of a name:

- line 1: `origin MINX,MINY`; then the map, x left to right, y top to bottom, the first letter
  of each node id at its position (trailing spaces are not printed);
- one `WARNING: overlapping labels at x,y (col c, row r): A B …` line per shared cell
  (the cell shows the node defined first); then `placed P of N nodes`.

```sh
python3 piet.py plot-part2.png < input.txt > input-plot.txt     # ~45 s
./test-plot-part2.sh     # byte-identical to plot-reference-part2.py on random inputs
python3 pietc.py --profile plot-profile-part2.txt plot-part2.pal plot-part2.png
```

`gen-plot-part2.py` makes inputs like the real one (duplicate and missing definitions, overlaps).

## Generic solution (the one that solves part 2)

The catch: a name can be described by **several lines, and all of them hold at the same time**
(`BF is -364,+244 from NN` and `BF is -364,+244 from CD`), and many names are never defined at all.
`X` can only be located by combining lines: one at a time, propagation finds 304 of the 920 nodes
in the real input, while solving the lines as one system determines 611, `X` included.

- `solution-generic.png` — the Piet program (1110×730), compiled from `solution-generic.pal`.
- `solution-generic.sh TARGET [input.txt]` — runs it; Piet can only read stdin, so the target name
  goes on the first input line.
- `reference-generic.py TARGET < input` — Python reference with a different method (exact
  Gauss-Jordan with fractions).
- `gen-generic.py N SEED [TARGET]` — random puzzles like the real one: zero, one or several lines
  per name, nodes that are located only by combining lines, nodes that cannot be located.
- `test-generic.sh` — examples (several targets each), random puzzles, and targets that only a
  coupled solution locates, against the reference. It also fails if the image is stale.

```sh
./solution-generic.sh X          # input.txt; ~30 s
./solution-generic.sh SHOVEL
./test-generic.sh
python3 pietc.py --profile profile-generic.txt solution-generic.pal solution-generic.png
```

How it works:

1. every name gets a node number (hash index); every line is an equation:
   `N = (x,y)`, `B - A = (dx,dy)`, `2C - A - B = 0`;
2. starting from the target, a BFS over shared names collects all the lines it depends on, in
   every direction (each node keeps a linked list of the lines that mention it);
3. those equations are eliminated in input order with integer, fraction-free Gaussian elimination
   (x and y share the coefficients, rows are divided by their gcd): each new row is reduced by
   the pivot rows found so far, then one of its variables becomes its pivot — never the target,
   unless it is the only variable left. With the target eliminated last, it is located exactly
   when a row reduces to `c·target = (kx,ky)`, and the answer is `(kx/c, ky/c)`.
   Otherwise: `cannot locate TARGET`.

On the real input the rows never get longer than 9 terms: the whole elimination is ~2000 term
updates.

## The algorithm (parts 1 and 2)

1. Parse every line into a 7-cell record `[name, kind, ref_a, ref_b, x, y, done]` on the heap.
   Names are hashed exactly (`h = h*131 + char`), the third word tells the kind (`at`, `between`,
   or an offset like `+17,-161`).
2. Build an open-addressing index name → record (size: a power of two ≥ 2n), and turn the
   `ref_a`/`ref_b` names into record numbers. Unknown names (like `H` in the example) are fine
   as long as SHOVEL doesn't depend on them.
3. Resolve SHOVEL with an explicit-stack DFS: a record is computed once its references are done.
   Only SHOVEL's dependencies are ever touched.

Speed with `piet.py`: ~30k Piet steps per input line, about 7 s for 1000 lines and 20 s for 3000.

## How a program becomes a picture

Piet has a single stack and no memory. `pietc.py` lays out the stack like this:

```
bottom [ heap[0] … heap[hsize-1] ] [ r34 … r1 r0 ] [ temporaries ] top
```

- Variables live in a fixed frame, so the compiler always knows their depth: reading is
  `roll` it up, `dup`, `roll` it back; writing is similar.
- The heap sits below the frame. `heap[i]` is at depth `temps + 35 + hsize - i`, computed at run time
  and passed to `roll`. Appending is `roll` the value under the frame.
- Constants are built at the cheapest codel cost (`push n` needs a block of n codels, so e.g.
  `35 = 5*7`).

Control flow is a dispatcher (the coloured row near the top). Each basic block ends by leaving the
id of the next block on the stack. For block k, the dispatcher row does `push 1, sub, dup, not, pointer`:
when the id reaches 0, `pointer` turns the DP down into block k's code, a vertical column of
codels. Each column ends in a white strip; the white strips slide into a white bus along the bottom
edge, then up the white left edge and back into the dispatcher. Id 0 never matches and runs into a
trap at the end of the row, which halts the program. Dispatching to block k costs 5k steps, so
the compiler profiles a sample input and gives the most frequently entered blocks the smallest ids.
The variables are initialised by the column at the top left.
