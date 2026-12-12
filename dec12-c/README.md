# December 12th in C

`solution-part1.c` is the solution: C, obfuscated and shaped like a Christmas tree (no
preprocessor lines, so every token is free to go wherever the outline wants it).

The input is a list of rooms, each with a map of room letters and a map of walls (`#`) and spaces
(`.`). The first room's map is expanded 8 times (every letter becomes that room's letter map), then
every letter becomes its wall map, and the answer is the length of the shortest path from any space
on the left edge to any space on the right edge.

- `solution-part1.c` — the tree. Reads the input on stdin. Optional argument `K`: the number of
  expansions of the first room's *letter* (default 9 = its map expanded 8 more times; example 5 of
  the puzzle is `K=1`).
- `solution-part1.sh [input-file [K]]` — compiles the tree on first use and runs it on `input.txt`
  (default) or the given file.
- `plain-part1.c` — the same algorithm, readable and commented.
- `compact-part1.c` — the code before shaping; `shape.py compact-part1.c > solution-part1.c`
  regenerates the tree (the tests check that it does).
- `reference-part1.py [file] [-k K]` — brute force: really expands the map and runs a BFS (only
  usable up to K≈4). `gen-part1.py SEED [LETTERS [N [M [WALL%]]]]` — random inputs, with maps of
  any size and openings anywhere on the border.
- `test-part1.sh` — the example (also CRLF / no final newline), the example at K=0..4 and 80
  random inputs against the brute force, 6 random inputs at K=7 against `plain-part1.c`, and a
  check that the tree is up to date with `compact-part1.c` (260 checks, ~3 min).

## How it works

The final map is 5^9 = 1,953,125 cells a side (3.8 trillion cells), so no BFS. But a block of the
map — "letter c expanded k times" — can only be entered and left through its open border cells.
Each block is summarised as a small weighted graph: its open border cells ("ports") plus the
junctions of its corridors, with every corridor contracted into one weighted edge, dead ends and
closed loops dropped. Level 0 is the wall map of a letter; a block of level k+1 is 25 copies of
level-k graphs glued along matching ports (edges of weight 1) and contracted again. The top block
is not contracted: a multi-source Dijkstra runs from its left ports to its right ports.

On the example this takes 0.4 s (~1 GB: the top level still has ~40 million nodes). Maps with many
junctions shrink much less: a random map with 30% walls at the same depth needs ~15 GB.
