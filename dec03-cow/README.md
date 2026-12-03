# December 3rd in COW

Counts the squares whose 4 corners are `#` in a map of `#` and `.`: axis aligned ones in part 1, rotated ones too in part 2.

## Files

- `squares-part1.cow`: the solution, pure moo code (COW has no comments)
- `gen-part1.py`: the generator that wrote `squares-part1.cow`, with the memory layout and the algorithm documented
- `cow.c`: a minimal COW interpreter
- `reference-part1.py`: plain Python solution, used only to check the COW one
- `test-part1.sh`: checks the part 1 puzzle examples in `examples-part1/` (the expected count is in the file name) and random maps against `reference-part1.py`

## Run

```sh
cc -O2 -o cow cow.c
./cow squares-part1.cow < input.txt
```

`python3 gen-part1.py > squares-part1.cow` regenerates the program. `sh test-part1.sh` rebuilds everything and runs the tests (`RANDOM_TESTS=200 sh test-part1.sh` runs more of them).

## Interpreter

It follows the [original COW](https://esolangs.org/wiki/COW) semantics, with two changes:

- `Moo` reads exactly one byte and EOF reads as 0. The original reads one char and throws away the rest of the line, which makes it impossible to read a map.
- cells are 64 bit.

## Algorithm

Each char of the map becomes a 16 cell frame on the tape, and `\n` becomes a separator frame. For every square size `k`, three shifted copies of the grid are kept in each frame: `H` (`k` columns right), `V` (`k` rows down) and `D` (both). A frame counts a square when `G and H and V and D` are all 1.

COW can only reach memory by walking to it, so the shifts are done one frame at a time with whole-tape passes. The values are moved with the `MMM` register. After each `k` the bottom row is dropped, because no bigger square can start there.

The cost is about O(W²·H²) pointer steps: a random 140×140 map takes about 5 s.

## Part 2: rotated squares

Files: `squares-part2.cow`, `gen-part2.py`, `reference-part2.py`, `test-part2.sh`, `examples-part2/`.

```sh
./cow squares-part2.cow < input.txt
```

A square at any rotation fits in a box of size `a+b` (`a ≥ 1`, `b ≥ 0`), with one corner on each side of the box. From its top corner `(r, c)`, the other corners are right `(r+b, c+a)`, bottom `(r+a+b, c+a−b)` and left `(r+a, c−b)`; `b = 0` gives the part 1 squares. The program loops on `a` outside and `b` inside. That way each shifted copy of the grid only moves forward (one row down or one column right per step), so no value that has been shifted out is ever needed again. The `a` loop and the `b` loop each have their own active region, and it shrinks by one row per step.

Shifting one row down means moving every value `W'` frames. A pass that moves values 16 frames costs the same as a 1 frame pass, so `W'` is split once into `16·q₁₆ + 4·q₄ + q₁` and a row shift takes `q₁₆ + q₄ + q₁` passes.

The cost is about O(n⁵) pointer steps: a random 60×60 map takes 0.7 s, 140×140 about 30 s.
