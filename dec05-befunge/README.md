# December 5th in Befunge

- `solution-part1.bf` — the solution, in [Befunge-93](https://esolangs.org/wiki/Befunge).
- `befunge.c` — a small homemade Befunge-93 interpreter (no interpreter was installed locally).
  Deviations from strict Befunge-93, all documented in the source: 128-bit cells with overflow
  detection, a playfield wider than 80x25, and `p`/`g` storage on a 1024x1024 grid.
- `reference-part1.py` — brute-force Python reference used by the tests.
- `test-part1.sh` — runs the examples in `examples-part1/` (expected answer in the file name)
  and 100 random button sets against the reference.

Run:

```sh
cc -O2 -o befunge befunge.c
./befunge solution-part1.bf < input.txt
./test-part1.sh
```

Idea:

- parse every `[...]` into a table in fungespace: first char, count of the following chars,
  last char, and the following chars read as a number (`[*12]` → `*`, 12; `[1->9]` → `1`, 3 chars, last `9`);
- count from 0 to (n+1)³−1 in base n+1: each digit is a button, digit n means "no press";
- the buttons: `[A]` is `d*10+A` (that also covers the display being `0`), `[*A]`, `[/A]`,
  `[bksp]` is `d/10`; `[oct]` and `[A->B]` share one digit loop (base 8 with no mapping, or base 10 mapping A to B);
- distinct values go into an open-addressing hash table (99991 slots, so up to ~45 buttons)
  stored as `-(d+1)`, because empty fungespace cells are spaces (32); every new value is added to the sum.

Assumption: the display is a number, so leading zeros vanish (`10` with `[1->0]` becomes `0`).

## Part 2

- `solution-part2.bf` — same parser and buttons; `reference-part2.py` / `test-part2.sh` / `examples-part2/` as above.

```sh
./befunge solution-part2.bf < input.txt
./test-part2.sh
```

With at most 4 digits there are only 10000 states, so it is a graph search from `0`:

- the Befunge stack itself is the worklist (DFS), with `-1` at the bottom as the "empty" sentinel;
- after each button, a result above 9999 is replaced by the current state (`e + (e>9999)*(cur-e)`),
  which is already visited, so "no effect" needs no extra branch;
- a 100x100 visited table lives in fungespace (rows 200–299); each newly reached value is marked,
  added to the sum and left on the stack to be expanded later.

## Animation

![part 1 running on the example](animation-part1.gif)

`animation-part1.gif` shows `solution-part1.bf` running on the example (431,690 instructions).
The first 120 steps get one frame each, then the frames speed up to the end; the current
instruction is outlined in cyan and the cells run since the last frames fade from orange.
The header shows the display, the buttons of the current combination and the running sum.

Regenerate (needs Pillow, plus gifsicle to shrink it):

```sh
python3 animate-part1.py examples-part1/4268.txt animation-part1.gif
gifsicle -O3 --lossy=40 --colors 16 animation-part1.gif -o animation-part1.gif
```
