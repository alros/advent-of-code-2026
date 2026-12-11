#!/bin/sh
# usage: ./solution-part1.sh [input-file [start-value]]     (default: input.txt)
# With a start value, the input file holds only the instructions and the value is fed to the
# Thue program as its first line.  Without it, the first line of the file is the start value.
# The Thue program reads stdin one line per `:::` rule.
cd "$(dirname "$0")" || exit 1
if [ $# -ge 2 ]; then
    { printf '%s\n' "$2"; cat "${1:-input.txt}"; } | python3 thue.py solution-part1.t
else
    python3 thue.py solution-part1.t < "${1:-input.txt}"
fi
