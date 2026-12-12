# 🎄 Advent of Code 2026 🎄

![Stars](https://img.shields.io/badge/stars%20⭐-24/24-yellow)
![Days Completed](https://img.shields.io/badge/days%20completed-12/12-green)

I’ve been doing [Advent of Code](https://adventofcode.com) for fun for many years (for example, in [2022](https://github.com/alros/advent-of-code-2022), [2023](https://github.com/alros/advent-of-code-2023), and [2024](https://github.com/alros/advent-of-code-2024)). This year, I decided to try something different: solving it with esoteric languages and AI.

Using AI for a coding challenge **IS** cheating, but I want to test my abilities with AI more than my coding skills. In particular, I want to show that it’s become pointless to hire developers based on an arbitrary number of years of experience with a specific language. We still need to hire for classic engineering skills (architecture, design, and the ability to validate results). We also need to start hiring for new engineering skills (using AI and agentic programming). But we can drop the “at least X years of experience with Y” requirement, because it’s more or less useless now.

Coding is simple today. Let’s focus on the other skills.

In case that wasn’t clear, I have no idea how to program in the languages used in this repository. If you open the source code, you can easily see why.

- December 1st [in Uiua](#december-1st).
- December 2nd [in Brainfuck](#december-2nd-in-brainfuck) and also [in Malbolge](#december-2nd-in-malbolge).
- December 3rd [in Cow](#december-3rd).
- December 4th [in LOLCODE](#december-4th).
- December 5th [in Befunge](#december-5th).
- December 6th [in Whitespace](#december-6th).
- December 7th [in Piet](#december-7th).
- December 8th [in Funciton](#december-8th).
- December 9th [in INTERCAL](#december-9th).
- December 10th [in FALSE](#december-10th).
- December 11th [in Thue](#december-11th).
- December 12th [in C](#december-12th-in-c), but obfuscated as a Christmas tree 🎄, and also in [Chef](#december-12th-in-chef)

## December 1st

Implemented in [Uiua](https://www.uiua.org/) -> [solution](./dec01-uiua).

This is what the code looks like:
```uiua
Parse ← ⊜⋕⊸≠@\n
Solve ← /×↙3⊏⍖⊃(°⊚⊛|◴)
┌─╴test
  ⍤"test failed" ≍186276 Solve Parse &fras "test.txt"
└─╴
&p Solve Parse &fras "input.txt"
```

## December 2nd in Brainfuck

Implemented in [Brainfuck](https://brainfuck.org/) -> [solution](./dec02-brainfuck).

To _keep it simple_, Claude first wrote [a minimal Brainfuck interpreter](dec02-brainfuck/bf.py), then used it to run its solutions 😅.

A snippet of code:
```brainfuck
  >[->+>++>++++<<<]<]       y  k=2
  >[->+>+++++>+<<<]<]       v  k=5
  >[->+>>++++++<<<]<]       r  k=0
  >[->+>+>+++++<<<]<]       o  k=1
  >[->+>+++>+++<<<]<]       g  k=3
```

## December 2nd in Malbolge

Implemented in [Malbolge](https://esolangs.org/wiki/Malbolge) -> [solution](./dec02-malbolge).

Malbolge may be the most difficult programming language in the world. Claude worked for about 24 hours, iterating multiple times on a code generator to find a possible solution that met all the language constraints (the worst was the memory limitation). Eventually, it worked.

The [solution of part 1](./dec02-malbolge/solution-part1.mb) consists of 393 lines like these:

```malbolge
bP&A@?>=<;:9876543210/.-,+*)('&%$T"!~}|;]yxwvutslUSRQ.yx+i)J9edFb4`_^]\yxwRQ)(TSRQ]m!G0KJIyxFvDa%_@?
"=<5:98765.-2+*/.-,+*)('&%$#"!~}|utyrqvutsrqjonmPkjihgfedc\DDYAA\>>Y;;V886L5322G//D,,G))>&&A##!7~5:{
y7xvuu,10/.-,+*)('&%$#"yb}|{zyxwvutmVqSohmOOjihafeHcEa`YAA\[ZYRW:U7SLKP3NMLK-I,GFED&%%@?>=6;|9y70/4u
210/o-n+k)"!gg$#"!x}`{zyxZvYtsrqSoRmlkjLhKfedcEaD_^]\>Z=XWVU7S6QPON0LKDI,GFEDCBA#?"=};438y6543s1r/o-
&%*k('&%e#d!~}|^z]xwvuWsVqponPlOjihgIeHcba`B^A\[ZY;W:UTSR4PI2MLKJ,,AFE(&B;:?"~<}{zz165v3s+*/pn,mk)jh
```

It took about a day to solve part 1, then Claude "learned" how to do it, and described the process in a skill. Using the skill, [part 2](./dec02-malbolge/solution-part2.mb) took only 7 minutes!

## December 3rd

Implemented in [Cow](https://esolangs.org/wiki/COW) -> [solution](./dec03-cow).

Again, Claude wrote a minimal interpreter, then coded a Python script to generate the final code in Cow 🐮.

The code looks like... this!

```cow
moO moO moO moO moO moO moO moO moO moO moO moO moO moO moO moO moO moO moO moO
moO moO moO moO moO moO moO moO moO moO moO moO moO moO moO moO moO moO moO moO
moO moO MoO MOO OOO mOo Moo MMM moO moO MMM MOO OOO mOo mOo mOo mOo mOo mOo mOo
mOo mOo mOo mOo MoO moO moO moO moO moO moO moO MoO moO moO MOo MOo MOo MOo MOo
MOo MOo MOo MOo MOo MMM moO moO moO MMM mOo mOo MoO moO moO MOO OOO mOo mOo MOo
```

## December 4th

Implemented in [LOLCODE](https://lolcode.org/) -> [solution](./dec04-lolcode).

A funny aspect is that Claude found a limitation in the standard LOLCODE interpreter available in Homebrew (v1.2) and built an extended interpreter based on the upcoming 1.3 spec. Without this trick, there could be no solution for this problem.

This is what that nonsense looks like:

```lolcode
HAI 1.3
  BTW DAY 4 PART 1: HOW SHORT CAN EACH KOLOR KODE BE?
  BTW A KODE FITZ A PERJOD p WEN ALL TEH LETTRZ AT i, i+p, i+2p... AGREE
  BTW (? IZ A JOKR AN AGREEZ WIF EVRYTHIN). TEH ANSWR IZ TEH SMALLEST p.
  CAN HAS STRING?
```

## December 5th

Implemented in [Befunge](https://codeberg.org/catseye/Befunge-93) -> [solution](./dec05-befunge).

Claude spent 8m 19s on part 1, including the time to code a Befunge interpreter, plus 4m 28s for part 2.

Befunge is based on a two-dimensional grid of cells containing the instructions, with the pointer moving through it and changing direction based on some conditions. This is what the example looks like when the code processes it in part 1.

![animation of befunge code](./dec05-befunge/animation-part1.gif)

## December 6th

Implemented in [Whitespace](https://esolangs.org/wiki/Whitespace) -> [solution](./dec06-whitespace).

Another easy run. The [README](./dec06-whitespace/README.md) explains how Claude wrote the solution technically (it created an interpreter and a compiler) and what logic was followed (the algorithm).

I asked Claude to generate a code-to-png function to see what the code looks like in [part 1](./dec06-whitespace/solution-part1.png) and [part 2](./dec06-whitespace/solution-part2.png).

![snippet of code](./dec06-whitespace/highlight-preview.png)

## December 7th

Implemented in [Piet](https://esolangs.org/wiki/Piet) -> [solution](./dec07-piet).

Part 1 went well in a few minutes, but part 2 was messy. After a bit of troubleshooting, it turned out that I didn’t give the correct specs. In the end, it’s all solved!

Piet code is a bitmap. The solution of December 7th is:

![solution](./dec07-piet/solution-generic.png)

## December 8th

Implemented in [Funciton](https://esolangs.org/wiki/Funciton) -> [solution](./dec08-funciton).

Programs in Funciton look a bit like circuit diagrams, for example:

```funciton
              ╓───╖
              ║ φ ║
              ╙─┬─╜
 ╔══════════╗ ┌─┴─╖
 ║ 67108922 ╟─┤ ǂ ╟─┐
 ╚══════════╝ ╘═╤═╝ │
                ├─┐ │
                └─┘ │
         ╔════╗   ┌─┴─╖
         ║ 10 ╟───┤ ǂ ╟────
         ╚════╝   ╘═╤═╝
           ╔════╗ ┌─┴─╖
           ║ 13 ╟─┤ ǂ ╟─┐
           ╚════╝ ╘═╤═╝ │
                    │   ├─┐
                    │   └─┘
```

## December 9th

Implemented in [INTERCAL](https://en.wikipedia.org/wiki/INTERCAL) -> [solution](./dec09-intercal).

INTERCAL is an old (the oldest?) esolang, and it’s a parody of the languages of the ’60s/’70s.

It looks like this:

```intercal
  DO ,1 <- #255
  DO ,2 <- #255
  DO ,1 SUB #35 <- #0
  DO ,2 SUB #35 <- #1
  DO ,1 SUB #46 <- #16
```

Bonus: this is the solution of part 2, represented as a GIF:

![day 9](./dec09-intercal/part2.gif)

## December 10th

Implemented in [FALSE](https://strlen.com/false-language/) -> [solution](./dec10-false).

In the creator’s own words:

> I designed this language in ’93 with two particular objectives: confusing everyone with an obfuscated syntax, and designing an as powerful language as possible with a tiny implementation

For this particular exercise, Claude implemented a FALSE interpreter, but the obfuscated syntax is still there:

```false
{ d: ( parent P -- bal )  search the subtree at P, return robots - shelters in it }
[ v;1ø|v:
  $r;&0=~ 1ø s;&0=~ -            { -1 for a robot, +1 for a shelter }
  1ø2*x;! 1ø2/x;! 1øq;*x;! 1øq;/x;!
  $$0>~[_]? t;+t:                { the edge to the parent is crossed |bal| times }
  \%\%
]d:
```

## December 11th

Implemented in [Thue](https://esolangs.org/wiki/Thue) -> [solution](./dec11-thue).

Programming in Thue means writing replacement rules in the form `<original string>::=<replacement string>`, then iterating over the applicable rules until no other rule can be applied. It’s quite interesting (if you like this kind of thing, obviously).

This "simple" example snippet performs a binary increment:
```thue
1_::=1++
0_::=1
01++::=10
11++::=1++0
_0::=_
_1++::=10
::=
_1111111111_
```

The processing starts from the last line, which serves as the input:
```
0: _1111111111_    [1_::=1++]
1: _1111111111++   [11++::=1++0]
2: _111111111++0   [11++::=1++0]
3: _11111111++00   [11++::=1++0]
4: _1111111++000   [11++::=1++0]
5: _111111++0000   [11++::=1++0]
6: _11111++00000   [11++::=1++0]
7: _1111++000000   [11++::=1++0]
8: _111++0000000   [11++::=1++0]
9: _11++00000000   [11++::=1++0]
10: _1++000000000  [_1++::=10]
halted after 11 steps, final state '10000000000'
```

The output above is the debug feature built into the interpreter that Claude wrote for the challenge:

```sh
python3 thue.py -t file.t
```

## December 12th in C

Implemented in [C](https://en.wikipedia.org/wiki/C_(programming_language)), which is NOT an esolang, but the solution is equally unreadable -> [solution](./dec12-c).

The original idea was to solve this day in [JollyScript](https://esolangs.org/wiki/JollyScript), which is an esolang with a festive theme, but the language is too limited to implement such a complex solution. So I did it in [obfuscated C with a source arranged to look like a Christmas tree](./dec12-c/solution-part1.c).

What the solution looks like with 1 recursive loop (the actual map with all the recursion loops would be 6·10¹²x6·10¹² pixel).

![solution](./dec12-c/animation.gif)

## December 12th in Chef

Implemented in [Chef](https://esolangs.org/wiki/Chef), and the program looks like a cooking recipe for Christmas (sort of!) -> [solution](./dec12-chef).

```chef
Put turkey into the 9th mixing bowl.
Fold goose into the 9th mixing bowl.
Roast the goose.
Take roast ham from refrigerator.
Put turkey into the 9th mixing bowl.
```
