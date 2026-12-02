# December 2nd — Brainfuck

## Part 1

`part1.bf` reads the robot program from stdin and prints the total distance.

```sh
python3 bf.py part1.bf < input.txt
```

Any interpreter works as long as it uses 8-bit wrapping cells and EOF reads as `0` or leaves the cell unchanged. Characters other than `roygbv` (e.g. newlines) are ignored. The decimal counter grows as needed, so the result has no fixed digit limit.

How it works: for each instruction letter with index `k` (r=0 … v=5), it computes `e = 6 + k - cur`. It then walks one step at a time, incrementing a decimal counter, until `e` reaches 0 or 6.

## Part 2

`part2.bf` prints the maximum distance over all rearrangements of the input.

```sh
python3 bf.py part2.bf < input.txt
```

The best order is always all `r`, then `v`, `b`, `g`, `y`, `o`: at each step, go to the farthest waypoint still available. Within a group, every letter after the first costs exactly 6. So while reading, the program adds 6 for every letter it has already seen. At the end it walks once into each group that is present, in that order, using the same walk as part 1. No letter counts are stored, so 8-bit cells never overflow.
