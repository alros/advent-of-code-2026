#!/bin/sh
# usage: ./solution-part1.sh [input-file]     (default: input.txt)
# Input: the starting value of acc on the first line, then the instructions.
# The Thue program reads stdin one line per `:::` rule.
cd "$(dirname "$0")" || exit 1
python3 thue.py solution-part1.t < "${1:-input.txt}"
