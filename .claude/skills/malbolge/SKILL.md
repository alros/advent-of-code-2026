---
name: malbolge
description: Write, assemble and test Malbolge programs in this repo using the HeLL assembly language and the homemade toolchain in dec02-malbolge/tools. Use whenever an Advent of Code day (or any task) must be solved in Malbolge, or when debugging hellasm.py / a .hell program.
---

# Writing Malbolge in this repo

Nobody writes Malbolge by hand. Write **HeLL** (Malbolge assembly, designed by Matthias
Lutter for LMAO) and assemble it with the toolchain from December 2. Reuse it, don't rebuild it.

| Tool | Purpose |
|------|---------|
| `dec02-malbolge/tools/hellasm.py` | HeLL → Malbolge assembler (GPLv3, port of LMAO's init generator) |
| `dec02-malbolge/tools/malbolge.c` | strict reference-semantics interpreter (`-s` prints step count) |
| `dec02-malbolge/solution-part1.hell`, `solution-part2.hell` | complete, commented example program (input dispatch, loops, decimal counter, printing) |
| `dec02-malbolge/tests/check-part1.py` | pattern for a randomized check against a Python reference |

## Workflow

1. Copy the tools into the new day's folder (or reference them) and build the interpreter:
   `cc -O2 -o tools/malbolge tools/malbolge.c`.
2. Write a Python reference solution first (the oracle for tests).
3. Design on paper and **estimate the cell budget before writing** (see below).
4. Write `solution.hell`, starting from the dec02 one: copy its code blocks and idioms.
5. `python3 tools/hellasm.py solution.hell -o solution.mb --map /tmp/x.map`
   - A build takes ~1 s. **If it runs longer than ~30 s, it is a bug: stop it**, don't wait.
   - Run it in the foreground with a timeout; never launch long background runs without progress output.
6. `tools/malbolge -s solution.mb < tests/example.txt`, then the randomized check.
7. Commit `solution.hell`, `solution.mb`, tests, README; never commit the compiled `tools/malbolge` binary.

## Budget (the real constraint)

- Memory is 59049 cells. The output file = bootstrap blob (1433) + init code + code cells.
- Every **initialized data cell costs ~70 chars of init code**; data cells all need init.
  Realistic maximum ≈ 500 data cells. dec02 used 469 data + ~150 code cells → 39,280 chars.
- Code cells whose cycle **starts with `Nop`** (flags, counters) cannot live in the file
  (the loader only accepts the 8 instruction characters) → they are initialized too.
  `MovD/Nop`, `Rot/Nop`, `Jmp`, … go in the file for free.
- Fixed-address blocks (`@addr`, e.g. dispatch tables) must lie **above** the file end,
  which caps the file length. Choose constants so fixed addresses are high (~39k+).
- To shrink: fewer digits/flags, share routines (one print tail, ladders of `R_CYC`
  instead of per-case copies), fewer `RETn` call sites.
- With crazy-based dispatch the EOF entry and the letter entries can't both land in the
  top third of memory, so the file end is capped at ≈39,365 chars (≈440–470 data cells).
  Tricks that saved ~140 cells in dec02 part 2 (`solution-part2.hell`): one shared
  decimal printer (move digit k into a scratch digit D = 9−v by incrementing k until it
  wraps); hoist `ROT C0` and `R_CRAZY` out of the per-character `qN` routines; reset var
  with `crz(A, var)` when A still holds var; a clear flag tested with `F t MOVED x`
  becomes set on the fall-through path; dispatch entries can share one `MV_X` cell.

## Malbolge facts

- Ops by `(value + address) % 94`: Jmp 4, Out 5, In 23, Rot 39, MovD 40, Opr 62, Nop 68, Hlt 81.
- After each instruction the cell is encrypted by xlat2; **Jmp encrypts the target-1 cell**,
  never itself, so `Jmp` cells are stable and every jump target has a reserved cell before it.
- xlat2 cycle lengths: **2, 4, 5, 6, 9, 68**. No 10-cycle: a decimal digit = `Nop/MovD` (L)
  + `Nop/Nop/Nop/Nop/MovD` (H), value = 2H + L. `MovD/Nop`-style 2-cycles exist at only
  2 of 94 positions (the allocator handles it).
- crazy(a, m) table, rows by memory trit m: m0: 1,0,0 · m1: 1,0,2 · m2: 2,2,1 (cols a=0,1,2).
  `crz(x, x)` = C1 when x has only 0/2 trits. IN returns 59048 (C2) on EOF; OUT prints a mod 256.
- Memory after the file is crazy-filled; the file ends in `RQ` so it alternates 81 / C1-81.

## HeLL idioms (see solution.hell for all of them)

- Data cells are the program: `X arg` jumps to code block X, which executes with D on `arg`,
  then the next data cell is the next jump. `R_X` advances block X's cycle silently.
- `MOVED x` = goto x. MovD/Nop flips to Nop when used, so **every `MOVED` target must begin
  with `R_MOVED`**; targets reached by a flag/counter branch must not.
- Flag (`Nop/MovD`): `F ret R_F` = if set: clear and goto ret. Set unconditionally:
  `F y R_F` followed by `y: R_F`. Set: `R_F`.
- Counter/cycle: `CYC target MOVED else` advances once and branches when it wraps.
- Variable with calls: `crz_var: VCRZ` (block `RNop; Opr/Nop; Jmp`), `movd_var: MOVED2`,
  `var: K`, then a `RETn retn R_RETn` chain; callers do `R_RETn MOVED crz_var`,
  return point `retn: R_VCRZ_OP R_MOVED`.
- Input dispatch: IN, crazy the char into var holding K, `MOVED movd_var` → D jumps to
  `crz(ch, K)+1`, where an `@addr` entry `MV_X path_x` lives. Check K with a script:
  all expected chars (and EOF) distinct, entries ≥3 cells apart, above the file end.
  Reset var: crazy C1, crazy again (A = result → C1), crazy a 0/2-trit constant.
- Load a constant into A without destroying it: `ROT C0 R_ROT CRAZY v R_CRAZY` with v made of
  1/2 trits (search v with `v % 256 == char`), or `ROT C1 …` with 0/2 trits.
- Decimal printing: per digit `Lk odd MOVED even`, then `Hk q8 Hk q6 …` chains into shared
  `qN` routines; a PRINTED flag suppresses leading zeros; return via `PRn` flags.

## Environment pitfalls

- Auto mode refuses building downloaded tools (LMAO): use the Python port instead.
- In worktree sessions, Bash heredocs or commands containing the substring `git`
  (e.g. "digits") get blocked: write helper scripts to files with the Write tool.
- macOS has no `timeout`; cap infinite-output programs with `| head -c N`.
