#!/bin/sh
# usage: ./solution-part1.sh [input-file]     (default: input.txt)
# The Funciton program reads stdin; the standard library in lib/ is loaded with it.
cd "$(dirname "$0")" || exit 1
python3 funciton.py lib solution-part1.fnc < "${1:-input.txt}"
echo
