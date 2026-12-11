#!/bin/sh
# usage: ./solution-part2.sh [input-file [target]]     (default: input.txt)
# With a target value, the input file holds only the instructions and the target is fed to the
# Thue program as its first line.  Without it, the first line of the file is the target value.
# The Thue program reads stdin one line per `:::` rule.  It runs on the C interpreter (built
# from thue.c on first use: the real input takes a couple of billion steps), or on thue.py if
# no C compiler is available.
dir=$(cd "$(dirname "$0")" && pwd) || exit 1
file=${1:-input.txt}
[ -e "$file" ] || file=$dir/$file
if [ ! -x "$dir/thue" ] || [ "$dir/thue.c" -nt "$dir/thue" ]; then
    cc -O2 -o "$dir/thue" "$dir/thue.c" 2>/dev/null || rm -f "$dir/thue"
fi
if [ -x "$dir/thue" ]; then run="$dir/thue"; else run="python3 $dir/thue.py"; fi
if [ $# -ge 2 ]; then
    { printf '%s\n' "$2"; cat "$file"; } | $run "$dir/solution-part2.t"
else
    $run "$dir/solution-part2.t" < "$file"
fi
