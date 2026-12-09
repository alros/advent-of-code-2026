#!/bin/sh
# usage: ./solution-part2.sh [input-file]     (default: input.txt)
# The INTERCAL program reads stdin.
cd "$(dirname "$0")" || exit 1
python3 intercal.py solution-part2.i < "${1:-input.txt}"
