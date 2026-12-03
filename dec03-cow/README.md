# December 3rd in COW

Counts the axis aligned squares whose 4 corners are `#` in a map of `#` and `.`.

## Files

- `squares.cow`: the solution, pure moo code (COW has no comments)
- `gen.py`: the generator that wrote `squares.cow`, with the memory layout and the algorithm documented
- `cow.c`: a minimal COW interpreter
- `reference.py`: plain Python solution, used only to check the COW one
- `test.sh`: checks the puzzle examples in `examples/` (the expected count is in the file name) and random maps against `reference.py`

## Run

```sh
cc -O2 -o cow cow.c
./cow squares.cow < input.txt
```

`python3 gen.py > squares.cow` regenerates the program. `sh test.sh` rebuilds everything and runs the tests (`RANDOM_TESTS=200 sh test.sh` runs more of them).

## Interpreter

It follows the [original COW](https://esolangs.org/wiki/COW) semantics, with two changes:

- `Moo` reads exactly one byte and EOF reads as 0. The original reads one char and throws away the rest of the line, which makes it impossible to read a map.
- cells are 64 bit.

## Algorithm

Each char of the map becomes a 16 cell frame on the tape, and `\n` becomes a separator frame. For every square size `k`, three shifted copies of the grid are kept in each frame: `H` (`k` columns right), `V` (`k` rows down) and `D` (both). A frame counts a square when `G and H and V and D` are all 1.

COW can only reach memory by walking to it, so the shifts are done one frame at a time with whole-tape passes. The values are moved with the `MMM` register. After each `k` the bottom row is dropped, because no bigger square can start there.

The cost is about O(W²·H²) pointer steps: a random 140×140 map takes about 5 s.
