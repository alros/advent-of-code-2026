# December 6th in Whitespace

- `solution-part1.ws` — the solution, in [Whitespace](https://esolangs.org/wiki/Whitespace):
  2 KB of nothing but spaces, tabs and linefeeds.
- `solution-part1.wsa` — the same program as readable mnemonics (`push`, `jz`, `call`…), with comments.
- `wsasm.py` — a tiny assembler: `.wsa` → `.ws` (labels, `.equ` constants).
- `ws.py` — a small homemade Whitespace interpreter (no interpreter was installed locally).
  Unbounded integers, sparse heap; `readc` stores -1 at end of input.
- `reference-part1.py` — Python reference using a different method (the node with minimum BFS eccentricity).
- `gen-grid.py` — random N×N grids with shuffled, sparse ids and random edge directions.
- `test-part1.sh` — runs the examples in `examples-part1/` (expected answer after the last `-` in the
  file name, including no-trailing-newline and CRLF variants) and 21 random grids (3×3 … 21×21)
  against the reference. It also fails if `solution-part1.ws` is stale.

Run:

```sh
python3 ws.py solution-part1.ws < input.txt
./test-part1.sh
# after editing the assembly source:
python3 wsasm.py solution-part1.wsa > solution-part1.ws
```

Idea (onion peeling):

- in a grid, corners have 2 neighbours, border nodes 3, inner nodes 4,
  so the outer ring is exactly the set of nodes with degree < 4;
- parse every `a-b,c,...` into an edge list on the heap and mark each id alive;
- each round: compute the degree of every alive node over the edges whose ends are both alive,
  then remove all nodes with degree < 4 at once; this peels off one ring;
- repeat until one node is left and print it (a round that would remove everything is
  not applied, so an even-sized grid prints one of the central nodes);
- the alive-node list and the edge list are compacted every round, so a 51×51 grid takes about 1 s.

Assumption: each connection is listed once (if both `1-2` and `2-1` appeared, degrees would be double-counted).

## Seeing the invisible code

`ws.py --highlight-to-png [OUT.png]` draws a program instead of running it (default output file:
the program name with `.png`; `wshighlight.py` does the drawing, with no dependencies):

- spaces are light red, tabs light blue and drawn 5 spaces wide, linefeeds are grey cells at the end of the line;
- every instruction is outlined in the colour of its kind (legend at the bottom); an instruction that
  crosses a linefeed gets an outline on each line.

```sh
python3 ws.py solution-part1.ws --highlight-to-png     # -> solution-part1.png
```

The first 30 instructions of part 1 (reading the first character and comparing it with `-1`, `-`, `,`, `\n`…):

![highlighted whitespace](./highlight-preview.png)

Full programs: [part 1](./solution-part1.png), [part 2](./solution-part2.png).

## Part 2

Nodes `1`, `2` and `3` have known coordinates; print the coordinates of another node.

- `solution-part2.ws` / `solution-part2.wsa` — the solution and its assembly source.
- `run-part2.sh` — takes the parameters on the command line. Whitespace cannot read `argv`, so the
  script sends them to the program as an extra first line of stdin (`X1 Y1 X2 Y2 X3 Y3 T`).
- `reference-part2.py` — Python reference: rebuilds the grid row by row, solves the map with fractions.
- `gen-grid-part2.py` — random grids (also even-sized) with ids 1, 2, 3 placed at random and a random
  affine placement (rotation, flip, shear, spacing, offset, negative coordinates), so the answer is known.
- `test-part2.sh` — the example below, plus 24 random grids checked against both the generator and the reference.

Usage: `./run-part2.sh X1,Y1 X2,Y2 X3,Y3 TARGET < input.txt`

Example, with the grid from part 1:

```
4--9--2
|  |  |
1--6--5
|  |  |
3--8--7
```

```sh
$ ./run-part2.sh 11,20 10,22 12,20 7 < examples-part1/example-6.txt
12,22
```

(node `1` at `11,20`, node `2` at `10,22`, node `3` at `12,20` → node `7` is at `12,22`)

For the real input:

```sh
./run-part2.sh 47,30 29,59 56,35 2026 < input.txt
./test-part2.sh
```

Idea:

- grid position without building the grid: BFS from a corner A (degree 2), then from B, the corner
  nearest to A (the other end of the same side). In an n×n grid `dA = r + c` and `dB = r + (n-1-c)`,
  so `p = dA + dB` and `q = dA − dB` are the row and the column, up to scale and offset;
- the BFS uses linked adjacency lists on the heap: edge k is stored as half-edges 2k and 2k+1, so the
  other end of half-edge h is `EDGES[h xor 1]`, computed as `h − 2·(h mod 2) + 1`;
- coordinates are an affine function of `(p, q)`, and the three known nodes fix it exactly. With
  Δ relative to node 1 and `D = Δp₂·Δq₃ − Δp₃·Δq₂`:

  `x = x₁ + (Δpₜ·(Δx₂·Δq₃ − Δx₃·Δq₂) + Δqₜ·(Δp₂·Δx₃ − Δp₃·Δx₂)) / D` (same for y)

  One formula covers every rotation, flip, spacing and offset, so there's no need to try the
  8 orientations of the grid. All the arithmetic is on integers, with one exact division at the end;
- prints `?` if nodes 1, 2, 3 lie on one line of the grid (the placement is then not determined).
