#!/bin/sh
# Tests for solution-part2.f: the examples (expected answer after the last '-' in the file name,
# also with CRLF and without the final newline), random inputs with one robot per maze checked
# against reference-part2.py, and the error reports.  ~1 min.
cd "$(dirname "$0")" || exit 1
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT

run() { python3 false.py solution-part2.f < "$1"; }
fail=0; pass=0
check() { # name got want
    if [ "$2" = "$3" ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL $1: got '$2' want '$3'"; fi
}
if [ "$1" != "random" ]; then
    for f in examples-part2/*.txt; do
        want=$(basename "$f" .txt); want=${want##*-}
        check "$f" "$(run "$f")" "$want"
        sed 's/$/\r/' "$f" > "$tmp/crlf.txt"
        check "$f crlf" "$(run "$tmp/crlf.txt")" "$want"
        printf '%s' "$(cat "$f")" > "$tmp/nonl.txt"
        check "$f no final newline" "$(run "$tmp/nonl.txt")" "$want"
    done
fi
# REGIONS CELLS_H CELLS_W ROBOTS STRIPS [flags]   (ROBOTS=1: one robot per strip)
for cfg in "1 1 1 1 1" "2 1 4 1 1" "3 3 1 1 1" "2 3 3 1 1" "1 12 12 1 1" "3 4 6 1 2 solvable" \
           "2 3 8 1 3 shelters=2" "3 3 9 1 3 solvable" "2 4 10 1 3 crlf solvable" \
           "2 5 7 1 2 nonl solvable" "2 3 12 1 4 solvable" "1 3 12 1 4 shelters=3 solvable" \
           "2 4 12 1 4 solvable" "3 3 9 1 4"; do
    for seed in 1 2 3; do
        set -- $cfg
        python3 gen-part1.py "$1" "$2" "$3" "$seed" "$4" "$5" $6 $7 > "$tmp/in.txt"
        check "random $cfg seed=$seed" "$(run "$tmp/in.txt")" "$(python3 reference-part2.py < "$tmp/in.txt" 2>&1)"
    done
done
if [ "$1" != "random" ]; then
    printf '#######\n#@.@.S#\n#######\n' > "$tmp/in.txt"
    check "shared maze" "$(run "$tmp/in.txt")" "error: two robots share a maze"
    printf '#####\n#@..#\n#####\n' > "$tmp/in.txt"
    check "no shelter" "$(run "$tmp/in.txt")" "error: the robots can never all reach a shelter"
fi
echo "passed $pass, failed $fail"
[ $fail -eq 0 ]
