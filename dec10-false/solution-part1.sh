#!/bin/sh
# usage: ./solution-part1.sh [input-file]     (default: input.txt)
# The FALSE program reads stdin.
cd "$(dirname "$0")" || exit 1
python3 false.py solution-part1.f < "${1:-input.txt}"
