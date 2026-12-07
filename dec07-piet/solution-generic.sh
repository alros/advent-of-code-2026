#!/bin/sh
# usage: ./solution-generic.sh TARGET [input.txt]
# Piet programs can only read stdin, so the target name goes on the first line.
# The image is drawn with 8x8-pixel codels (--codel 8).
cd "$(dirname "$0")" || exit 1
[ -n "$1" ] || { echo "usage: $0 TARGET [input-file]" >&2; exit 2; }
{ echo "$1"; cat "${2:-input.txt}"; } | python3 piet.py --codel 8 solution-generic.png
