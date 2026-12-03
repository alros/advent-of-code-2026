# December 2 – Malbolge

`solution.mb` is a real Malbolge program: it runs on any interpreter that follows
Ben Olmstead's reference semantics, reads the robot program from stdin and prints the
total distance.

```sh
cc -O2 -o tools/malbolge tools/malbolge.c
tools/malbolge solution.mb < tests/example1.txt   # 11
python3 tests/check.py                             # compares with a Python reference
```

Nobody writes Malbolge by hand. The program is written in **HeLL**, the Malbolge assembly
language designed by Matthias Lutter for his assembler
[LMAO](https://lutter.cc/malbolge/assembler.html), and assembled by `tools/hellasm.py`:

```sh
python3 tools/hellasm.py solution.hell -o solution.mb
```

| File | What it is |
|------|------------|
| `solution.hell` | the solution in HeLL (the comments explain the tricks) |
| `solution.mb` | the generated Malbolge program (~39 KB) |
| `tools/hellasm.py` | HeLL → Malbolge assembler (GPLv3: its initialization generator is a Python port of LMAO's) |
| `tools/malbolge.c` | strict Malbolge interpreter |
| `tests/` | the examples and a randomized check against a Python reference |

How the program works, in short:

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
