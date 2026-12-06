#!/bin/sh
# Usage: ./run-part2.sh X1,Y1 X2,Y2 X3,Y3 TARGET < input.txt
# Whitespace programs cannot read command-line arguments, so the parameters
# are sent to solution-part2.ws as an extra first line of stdin.
if [ $# -ne 4 ]; then
    echo "usage: $0 X1,Y1 X2,Y2 X3,Y3 TARGET < input.txt" >&2
    exit 2
fi
cd "$(dirname "$0")" || exit 1
{ echo "$1 $2 $3 $4"; cat; } | python3 ws.py solution-part2.ws
