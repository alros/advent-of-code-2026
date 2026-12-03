# December 2 – Malbolge

`solution-part1.mb` and `solution-part2.mb` are real Malbolge programs: they run on any
interpreter that follows Ben Olmstead's reference semantics, read the robot program from
stdin and print the total distance (part 2: the largest distance over all rearrangements
of the program).

```sh
cc -O2 -o tools/malbolge tools/malbolge.c
tools/malbolge solution-part1.mb < tests/example1.txt   # 11
tools/malbolge solution-part2.mb < tests/example1.txt   # 31
python3 tests/check-part1.py                             # compares with a Python reference
python3 tests/check-part2.py
```

Nobody writes Malbolge by hand. The program is written in **HeLL**, the Malbolge assembly
language designed by Matthias Lutter for his assembler
[LMAO](https://lutter.cc/malbolge/assembler.html), and assembled by `tools/hellasm.py`:

```sh
python3 tools/hellasm.py solution-part1.hell -o solution-part1.mb
python3 tools/hellasm.py solution-part2.hell -o solution-part2.mb
```

| File | What it is |
|------|------------|
| `solution-part1.hell` | part 1 in HeLL (the comments explain the tricks) |
| `solution-part1.mb` | the generated Malbolge program (~39 KB) |
| `solution-part2.hell` | part 2 in HeLL, built on part 1 |
| `solution-part2.mb` | the generated Malbolge program (~39 KB) |
| `tools/hellasm.py` | HeLL → Malbolge assembler (GPLv3: its initialization generator is a Python port of LMAO's) |
| `tools/malbolge.c` | strict Malbolge interpreter |
| `tests/` | the examples and a randomized check against a Python reference |

How part 1 works, in short:

- Control flow lives in data cells; the actual instructions are self-modifying
  code cells whose xlat2 cycles double as state: a 6-cycle holds the current waypoint,
  2-cycles and 5-cycles hold the six decimal digits of the total.
- The input character is crazied into a variable, which turns each letter into a
  different memory address; a `MovD` through that variable jumps into a dispatch table.
- Moving to letter *t* advances the 6-cycle by (6−t) mod 6, counts steps until it wraps,
  then advances it by *t*.
- About 37,000 of the program's 39,280 characters are initialization code that writes
  the real program into high memory at run time.

Limits: input may contain only `roygbv`, `\n` and `\r`; the total must be below 1,000,000.

How part 2 works:

- The best order is always all `r`, then `v`, `b`, `g`, `y`, `o`; inside a group every
  letter after the first costs exactly 6.
- While reading, a flag per letter records whether it was seen; a repeated letter adds 6
  by running the part 1 counting loop for one full turn of the waypoint cycle, so the
  robot stays on `r`. No letter counts are stored.
- At the end of the input the program walks once into each group that is present, in
  that order, with the part 1 move.
- To fit under the size limit, the six digits are printed by one shared routine: each
  digit is first moved into a scratch digit.
