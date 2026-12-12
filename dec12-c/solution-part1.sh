#!/bin/sh
# usage: ./solution-part1.sh [input-file [K]]     (default: input.txt, K = 9)
# Compiles solution-part1.c on first use (or when it changed) and feeds it the input on stdin.
# K is the number of expansions of the letter T (the first room if there is no T): 9 = room T's
# map expanded 8 more times.
cd "$(dirname "$0")" || exit 1
if [ ! -x solution-part1 ] || [ solution-part1.c -nt solution-part1 ]; then
    cc -O2 -w -o solution-part1 solution-part1.c || exit 1
fi
./solution-part1 ${2:-} < "${1:-input.txt}"
