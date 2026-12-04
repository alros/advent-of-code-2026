# December 4th in LOLCODE

- `solution-part1.lol` / `solution-part2.lol` — the solutions, in [LOLCODE](https://github.com/justinmeza/lolcode-spec) 1.3 (uses the `STRING` library for `LEN` / `AT`).
- `lol.py` — a small homemade LOLCODE interpreter (1.2 core + the 1.3 `STRING` library).
  Homebrew's `lci` is v0.10.5 (LOLCODE 1.2), which has no way to read single characters of a string.
- `reference-part1.py` — brute-force Python reference used by the tests.
- `test-part1.sh` / `test-part2.sh` — run the examples in `examples-part1/` / `examples-part2/` (expected answer in the file name) and random inputs against the reference (part 2 joins the lines and reuses the part 1 reference).

Run:

```sh
python3 lol.py solution-part1.lol < input.txt
python3 lol.py solution-part2.lol < input.txt
./test-part1.sh
./test-part2.sh
```

Idea: a code fits a pattern of length `p` iff, for every residue `r < p`, all the
known letters at positions `r, r+p, r+2p, …` agree (`?` agrees with anything).
The answer for a line is the smallest such `p`; the output is the sum over all lines.

Part 2: the same, after joining all the lines into one code (`SMOOSH`).
