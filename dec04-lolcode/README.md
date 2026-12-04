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

---

# Notes

I asked Claude to explain this part:

```
`lol.py` — a small homemade LOLCODE interpreter (1.2 core + the 1.3 `STRING` 
library). Homebrew's `lci` is v0.10.5 (LOLCODE 1.2), which has no way to read 
single characters of a string.
```

and this is its explanation:

```
No. lol.py doesn't add anything I invented. CAN HAS STRING? with I IZ STRING'Z 
LEN … MKAY and I IZ STRING'Z AT … MKAY is the STRING library from LOLCODE 1.3, 
as implemented on the future branch of lci, the reference interpreter. Both 
solutions use only those 1.3 features, so they should run unchanged on that 
interpreter. The catch is that I couldn't confirm it: building lci future from 
source was blocked earlier in this session.

The README wording does need clarifying, though. Pure LOLCODE 1.2, which is what 
Homebrew's lci 0.10.5 runs, really can't solve this problem as given:
- A string can't be taken apart. You can build one (SMOOSH, :{var}), compare two 
whole strings (BOTH SAEM) and cast them, but you can't get its length or read a 
single character.
- GIMMEH reads a whole line at a time, so you can't read the input one character 
at a time either.

The only 1.2 workaround would be to reformat the input first, for example one 
character per line. That breaks your rule of reading the raw input from stdin or 
input.txt. So it isn't a language extension, but 1.3 (or an interpreter that 
supports it) is needed for a clean solution.

Two small caveats about lol.py:
- It doesn't implement all of 1.3. It has the 1.2 core plus STRING'Z LEN and 
STRING'Z AT, and has no BUKKITs or other libraries.
- It's a bit more forgiving than lci in places: an optional MKAY at the end of a 
line, and AN allowed between VISIBLE arguments. The solutions don't rely on 
either.

result: lol.py doesn't extend LOLCODE. The solutions use the standard 1.3 STRING 
library (LEN/AT), which pure 1.2 lacks, and without it the problem can't be 
solved on the raw input.
```
