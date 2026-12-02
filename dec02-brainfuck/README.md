# December 2nd — Brainfuck

`solution.bf` reads the robot program from stdin and prints the total distance.

```sh
python3 bf.py solution.bf < input.txt
```

Any interpreter works as long as it uses 8-bit wrapping cells and EOF reads as `0` or leaves the cell unchanged. Characters other than `roygbv` (e.g. newlines) are ignored. The decimal counter grows as needed, so the result has no fixed digit limit.

How it works: for each instruction letter with index `k` (r=0 … v=5), it computes `e = 6 + k - cur`. It then walks one step at a time, incrementing a decimal counter, until `e` reaches 0 or 6.
