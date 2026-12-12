# Day 12, part 1, in Chef: a Christmas Feast

[Chef](https://esolangs.org/wiki/Chef) programs are recipes. `solution-part1.chef` is
**Christmas Feast**, which serves the answer, and **Roast Turkey**, its auxiliary recipe. The
ingredients are the trimmings (turkey, chestnuts, brussels sprouts, pigs in blankets, mulled
wine…), the loops are kitchen verbs (`Baste the roast ham.` … `Carve until basted.`), and every room of the puzzle is a guest.

```
./solution-part1.sh                 # input.txt, K = 9  ->  969026638395306 (3.5 s)
./solution-part1.sh examples-part1/example1-19472200.txt     # -> 19472200
./solution-part1.sh some-input.txt 3                          # expand only 3 times
./test-part1.sh                     # 226 checks, about 1.5 minutes
```

## Files

| file | what |
|---|---|
| `solution-part1.chef` | the recipe (generated, about 1500 lines) |
| `gen-solution-part1.py` | writes the recipe: `python3 gen-solution-part1.py > solution-part1.chef` |
| `solution-part1.sh` | builds the interpreter, turns the input into numbers, runs the recipe |
| `chef.c` | a Chef interpreter in C (fast enough for the real input: 3.5 s) |
| `chef.py` | an independent Chef interpreter in Python, to cross-check `chef.c` |
| `tests/features.chef` | a small recipe that uses every Chef statement, for both interpreters |
| `reference-part1.py` | the same model in plain Python, with Dijkstra instead of sweeps |
| `gen-part1.py` | random inputs that meet the recipe's assumption (see below) |
| `test-part1.sh` | the tests |

No Chef interpreter was installed, and downloaded ones can't run here, so I wrote two from
[the specification](https://www.dangermouse.net/esoteric/chef.html).

## How the feast is cooked

The idea is the one in `../dec12-c`: never expand the map; summarise blocks instead. On the
example and on the real input, every block at every level opens only at the middle cell of
each side. The C solution finds this, and so do the tests. So a block, "room X expanded k
times", is fully described by six numbers: the shortest distances between its four doors
(N–E, N–S, N–W, E–S, E–W, S–W).

* **Level 0.** Each cell of a wall map is a block (open: all distances 0; wall: all
  infinite, 10^17). Roast Turkey summarises every room's wall map.
* **Each next level.** Roast Turkey summarises every room's letter map, where each letter is a
  block from the level below.
* **Serving.** The last roast is room T's letter map (the first room if there is no T). Its
  W–E distance is served.

**Roast Turkey (one summary).**

* Every block of the grid has a label for each of its four doors.
* Starting from the N, E and S doors of the big block in turn, the labels are relaxed by
  raster sweeps over the grid, backwards then forwards, until nothing changes:
  * a door gets its neighbour's facing door + 1;
  * then each door gets any other door of its block + that block's distance.
* A sweep pops the label records from one mixing bowl and pushes them onto another. That
  reverses their order, so the next sweep runs the other way for free.
* The labels of the row just finished wait in a queue. Chef has no queue, so it's a bowl: the
  oldest value is folded from the top, and the new one is put on top and stirred to the
  bottom (`Stir parsnips into the 11th mixing bowl.`).
* Chef has no comparison, only "is it zero?". So min(a, b) is a − s·(a − b), where
  s = (a − b + 10^18) / 10^18 is 1 when a ≥ b and 0 otherwise.

The main recipe reads the invitation one character at a time (Chef reads numbers only). It
keeps the letter maps, the wall maps and the guest letters in separate bowls, and builds a
seating chart: a bowl where depth c holds the room of character code c. It then orders K + 1
roasts. The auxiliary recipe gets a copy of every bowl at each `Serve with Roast Turkey.`, so
that call is never made inside a hot loop.

## Limitations

* **The middle-door assumption.** The recipe is right only when every block opens only at the
  middle of each side. This holds for the example and the real input: the C solution, which
  makes no assumption, gives the same answers. Inputs with doors anywhere need the general
  port graphs of `../dec12-c`, which would be a very long recipe.
* **Square maps of odd size.** All letter maps must have one size and all wall maps another,
  as in the puzzle.
* **Input as numbers.** Chef can't read text, so `solution-part1.sh` sends K, then every byte
  of the input as a number (`od -An -v -tu1`), then 0 to mark the end. CRLF and a missing final
  newline both work.
* **K ≥ 1.** K = 0, the bare T map, isn't supported.
* **No path.** If there is none, the recipe serves 10^17 or more.
* **Interpreter choices.** The spec leaves some things open; both interpreters pick the same
  way:
  * integers are 64-bit, and `Divide` truncates;
  * `Take` reads the next whitespace-separated integer, and 0 at end of input;
  * a dry value is served as a decimal number with no separator;
  * an auxiliary recipe's first mixing bowl is placed on the caller's first bowl, bottom
    first;
  * the past-tense verb at a loop's end must start with the loop's verb (minus a final
    "e").
* **Speed.** `chef.py` is much slower than `chef.c`. The tests run it only on the example.
