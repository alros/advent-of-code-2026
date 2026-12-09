#!/bin/sh
# usage: ./solution-part1.sh [input-file]     (default: input.txt)
# The INTERCAL program reads stdin.
cd "$(dirname "$0")" || exit 1
python3 intercal.py solution-part1.i < "${1:-input.txt}"
