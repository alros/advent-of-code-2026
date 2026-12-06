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
