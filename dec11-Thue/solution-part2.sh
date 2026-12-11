#!/bin/sh
# usage: ./solution-part2.sh [input-file [target]]     (default: input.txt)
# With a target value, the input file holds only the instructions and the target is fed to the
# Thue program as its first line.  Without it, the first line of the file is the target value.
# The Thue program reads stdin one line per `:::` rule.
cd "$(dirname "$0")" || exit 1
if [ $# -ge 2 ]; then
    { printf '%s\n' "$2"; cat "${1:-input.txt}"; } | python3 thue.py solution-part2.t
else
    python3 thue.py solution-part2.t < "${1:-input.txt}"
fi
