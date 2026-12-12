# December 12th in C

`solution-part1.c` is the solution: C, obfuscated and shaped like a Christmas tree (no
preprocessor lines, so every token is free to go wherever the outline wants it).

The input is a list of rooms, each with a map of room letters and a map of walls (`#`) and spaces
(`.`). Room `T`'s map (the first room's, if there is no `T`) is expanded 8 times (every letter becomes that room's letter map), then
every letter becomes its wall map, and the answer is the length of the shortest path from any space
on the left edge to any space on the right edge.

- `solution-part1.c` — the tree. Reads the input on stdin. Optional argument `K`: the number of
  expansions of the *letter* `T` (default 9 = room T's map expanded 8 more times; example 5 of the
  puzzle is `K=1`). The start is room `T`, wherever it is in the input; the first room only if
  there is no `T`.
- `solution-part1.sh [input-file [K]]` — compiles the tree on first use and runs it on `input.txt`
  (default) or the given file.
- `plain-part1.c` — the same algorithm, readable and commented (`plain-part1 K -v` prints the size
  of the graphs at every level).
- `dense-part1.c` — the first, simpler version (every open border cell kept, no pruning): exact
  but its memory grows with the side of the map, so it is only an independent check for small K.
- `compact-part1.c` — the code before shaping; `shape.py compact-part1.c > solution-part1.c`
  regenerates the tree (the tests check that it does).
- `reference-part1.py [file] [-k K]` — brute force: really expands the map and runs a BFS (only
  usable up to K≈4 on the example, K=1 on the real input). `gen-part1.py SEED [LETTERS [N [M
  [WALL%|maze]]]]` — random inputs: maps of any size with openings anywhere on the border, or
  random perfect mazes with one opening per side like the real input.
- `animate-part1.py [file] [-k K] [-o out.gif]` — writes `animation.gif` (default: `input.txt`,
  K=1), an animation of what the search explores, drawn on the final map. It runs the same
  algorithm, but every contracted edge keeps its corridor of cells. The GIF starts from the map
  (walls red, background white). Each step pops one node of the Dijkstra and paints gray the
  corridors it relaxes. Dead ends and pruned pieces of blocks are never explored, so they stay white.
  When a right port is reached, the shortest path turns Christmas green and stays on screen for 4
  seconds, then the GIF loops. The GIF encoder is a few lines of pure Python (no Pillow). Only small K can be drawn (the
  side is m·n^K cells: 361 at K=1 on the real input, 6859 at K=2).
- `test-part1.sh` — the example (also CRLF / no final newline), the example at K=0..4 and 80
  random inputs against the brute force, random inputs and mazes against the dense version, the
  tree against `plain-part1.c` at K=7, the real `input.txt` if present (brute force at K=1, dense
  at K≤3, readable version at K=9), and a check that the tree is up to date with
  `compact-part1.c` (277 checks, ~3 min).

## How it works

The real input has 36 rooms of 19×19: the final map is 19^10 ≈ 6·10^12 cells a side, so no BFS.
But a block of the map — "letter c expanded k times" — can only be entered and left through its
open border cells. Each block is summarised as a small weighted graph: its open border cells
("ports") plus the junctions of its corridors. Dead ends are pruned repeatedly, every corridor is
contracted into one weighted edge, and any piece of the block that touches its border only once is
dropped with its port (a shortest path would have to leave where it came in), so ports are kept
as a sparse sorted list. Level 0 is the wall map of a letter; a block of level k+1 is n×n copies of
level-k graphs glued along ports with the same offset (edges of weight 1) and contracted again. A
multi-source Dijkstra then crosses the top block from its left ports to its right ports.

On the real input every block keeps at most 4 live ports and the whole level has 102 nodes, so it
runs in 0.01 s (the answer is ~7.4·10^14, hence 64-bit offsets and distances). That is a property
of the input: with random letter maps, every border opening of a block stays alive and the graphs
grow ~n² per level (fine for the tests up to K≈7, hopeless at K=9).
