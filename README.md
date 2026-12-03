# 🎄 Advent Of Code 2024 🎄

![Stars](https://img.shields.io/badge/stars%20⭐-6-yellow)
![Days Completed](https://img.shields.io/badge/days%20completed-3-green)
![Days Partially Completed](https://img.shields.io/badge/days%20partially%20completed-0-silver)

I’ve been doing [Advent of Code](https://adventofcode.com) for fun for many years (for example, in [2022](https://github.com/alros/advent-of-code-2022), [2023](https://github.com/alros/advent-of-code-2023), and [2024](https://github.com/alros/advent-of-code-2024)). This year, I decided to try something different: solving it with esoteric languages and AI.

Using AI for a coding challenge **IS** cheating, but I want to test my abilities with AI more than my coding skills. In particular, I want to show that it’s become pointless to hire developers based on an arbitrary number of years of experience with a specific language. We still need to hire for classic engineering skills (architecture, design, and the ability to validate results). We also need to start hiring for new engineering skills (using AI and agentic programming). But we can drop the “at least X years of experience with Y” requirement, because it's more or less useless now.

Coding is simple today. Let’s focus on the other skills.

In case that wasn’t clear, I have no idea how to program in the languages used in this repository. If you open the source code, you can easily see why.

- [December 1st](#december-1st) in Uiua.
- [December 2nd](#december-2nd-in-brainfuck) in Brainfuck.
- [December 2nd](#december-2nd-2-in-malbolge) in Malbolge.
- [December 3rd](#december-3rd) in Cow.

## December 1st

Implemented in [Uiua](https://www.uiua.org/) -> [solution](./dec01-uiua).

![part1.png](./dec01-uiua/part1.png)

## December 2nd in Brainfuck

Implemented in [Brainfuck](https://brainfuck.org/) -> [solution](./dec02-brainfuck).

To _keep it simple_, Claude first wrote [a minimal Brainfuck interpreter](dec02-brainfuck/bf.py), then used it to run its solutions 😅.

## December 2nd in Malbolge

Implemented in [Malbolge](https://esolangs.org/wiki/Malbolge) -> [solution of part 1](.dec02-malbolge).

Malbolge may be the most difficult programming language in the world. Claude worked for about 24 hours, iterating multiple times on a code generator to find a possible solution that met all the language constraints (the worst was the memory limitation). Eventually, it worked.

## December 3rd

Implemented in [Cow](https://esolangs.org/wiki/COW) -> [solution](./dec03-cow).

Again, Claude wrote a minimal interpreter, then coded a python script to generate the final code in Cow 🐮.
