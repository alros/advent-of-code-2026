# December 7th in Piet

![solution](solution-generic.png)

`solution-generic.png` is the solution, in [Piet](https://www.dangermouse.net/esoteric/piet.html):
1645×197 codels drawn as 8×8-pixel squares (174 KB). It locates any node given as a parameter:
`SHOVEL` for part 1, `X` for part 2.

- `solution-generic.pal` — the readable source it is compiled from (a tiny structured language).
- `solution-generic.sh TARGET [input.txt]` — runs it; Piet can only read stdin, so the target name
  goes on the first input line.
- `pietc.py` — a homemade compiler `.pal` → Piet `.png` (stdlib only, it writes the PNG itself).
- `piet.py` — a homemade Piet interpreter (no interpreter was installed locally), npiet semantics,
  unbounded integers; `--codel N`, `--steps`, `--trace`.
- `reference-generic.py TARGET < input` — Python reference with a different method (exact
  Gauss-Jordan with fractions).
- `gen-generic.py N SEED [TARGET]` — random puzzles like the real one: zero, one or several lines
  per name, nodes that are located only by combining lines, nodes that cannot be located.
- `profile-generic.txt` — a random puzzle used for profile-guided compilation.
- `test-generic.sh` — the examples in `examples-part1/` and `examples-generic/` (several targets
  each, with CRLF and no-trailing-newline variants), random puzzles, and targets that only a
  coupled solution locates, against the reference. It also fails if the image is stale.

Run:

```sh
./solution-generic.sh X          # part 2, reads input.txt; ~45 s
./solution-generic.sh SHOVEL     # part 1
./test-generic.sh
# after editing the source:
python3 pietc.py --profile profile-generic.txt --max-height 100 --hot-height 200 --decorate --codel 8 solution-generic.pal solution-generic.png
# debug the compiled stack code without the image:
(echo X; cat input.txt) | python3 pietc.py --sim solution-generic.pal
```

## The catch

A name can be described by **several lines, and all of them hold at the same time**
(`BF is -364,+244 from NN` and `BF is -364,+244 from CD`), and many names are never defined at
all. On the real input `X` cannot be found by following definitions (`X is -84,-101 from DNNBJ`,
`DNNBJ is +461,-75 from HPNC`, and `HPNC` is never defined): it can only be located by combining
lines. One line at a time, propagation finds 304 of the 920 nodes; solving the lines as one
system determines 611, `X` included.

## The algorithm

1. Every name gets a node number (exact hash `h = h*131 + char`, open-addressing index); every
   line is an equation: `N = (x,y)`, `B - A = (dx,dy)`, `2C - A - B = 0`.
2. Starting from the target, a BFS over shared names collects all the lines it depends on, in
   every direction (each node keeps a linked list of the lines that mention it).
3. Those equations are eliminated in input order with integer, fraction-free Gaussian elimination
   (x and y share the coefficients, rows are divided by their gcd): each new row is reduced by the
   pivot rows found so far, then one of its variables becomes its pivot — never the target, unless
   it is the only variable left. With the target eliminated last, it is located exactly when a row
   reduces to `c·target = (kx,ky)`, and the answer is `(kx/c, ky/c)`. Otherwise:
   `cannot locate TARGET`.

On the real input the rows never get longer than 9 terms: the whole elimination is ~2000 term
updates (~200M Piet steps in total, mostly parsing).

## How a program becomes a picture

Piet has a single stack and no memory. `pietc.py` lays out the stack like this:

```
bottom [ heap[0] … heap[hsize-1] ] [ r65 … r1 r0 ] [ temporaries ] top
```

- Variables live in a fixed frame, so the compiler always knows their depth: reading is
  `roll` it up, `dup`, `roll` it back; writing is similar.
- The heap sits below the frame. `heap[i]` is at depth `temps + 66 + hsize - i`, computed at run
  time and passed to `roll`. Appending is `roll` the value under the frame.
- Constants are built at the cheapest codel cost (`push n` needs a block of n codels, so e.g.
  `35 = 5*7`).

Control flow is a dispatcher (the row along the top). Each basic block ends by leaving the id of
the next block on the stack. For block k, the dispatcher row does `push 1, sub, dup, not, pointer`:
when the id reaches 0, `pointer` turns the DP down into block k's code, a vertical column of
codels. Each column ends in a white strip; the white strips slide into a white bus along the bottom
edge, then up the white left edge and back into the dispatcher. Id 0 never matches and runs into a
trap at the end of the row, which halts the program. Dispatching to block k costs 5k steps, so the
compiler profiles a sample input and gives the most frequently entered blocks the smallest ids.
Block 1 creates the variables; the tiny column at the top left only pushes its id.

The look:

- tall blocks are cut into chained blocks of at most 100 codels (200 for the blocks that make 90%
  of the dispatches, since every cut costs a dispatch per execution), so the columns have similar
  heights;
- the black gaps between columns are never executed, so `--decorate` paints them: next to each
  codel of code, other shades of its colour (every instruction shows as a 5-wide brick); below a
  column's last instruction, a dark band in its colour around the white return strip. A painted
  codel never has the colour of an executed neighbour (that would change a block, and a `push`),
  and the codels that execution must bump into stay black;
- `--codel 8` draws every codel as an 8×8 square; the PNG uses a palette.
