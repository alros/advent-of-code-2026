#!/bin/sh
# Tests for solution-part2.f: the examples (expected answer after the last '-' in the file name,
# also with CRLF and without the final newline), random solvable inputs with one robot per maze
# checked against reference-part2.py, and the error reports.  Every case also runs on a copy
# whose breadth-first threshold is 0, so that regions with 3+ robots take the IDA* path.  ~3 min.
cd "$(dirname "$0")" || exit 1
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT
sed 's/16777216/0/' solution-part2.f > "$tmp/ida.f"

fail=0; pass=0
check() { # name got want
    if [ "$2" = "$3" ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL $1: got '$2' want '$3'"; fi
}
both() { # name input want
    check "$1" "$(python3 false.py solution-part2.f < "$2")" "$3"
    check "$1 (IDA*)" "$(python3 false.py "$tmp/ida.f" < "$2")" "$3"
}
for f in examples-part2/*.txt; do
    want=$(basename "$f" .txt); want=${want##*-}
    both "$f" "$f" "$want"
    sed 's/$/\r/' "$f" > "$tmp/crlf.txt"
    both "$f crlf" "$tmp/crlf.txt" "$want"
    printf '%s' "$(cat "$f")" > "$tmp/nonl.txt"
    both "$f no final newline" "$tmp/nonl.txt" "$want"
done
# REGIONS CELLS_H CELLS_W ROBOTS STRIPS [flags]   (ROBOTS=1: one robot per strip)
for cfg in "1 1 1 1 1" "2 1 4 1 1" "3 3 1 1 1" "2 3 3 1 1" "1 12 12 1 1" "3 4 6 1 2 solvable" \
           "2 3 8 1 3 shelters=2 solvable" "3 3 9 1 3 solvable" "2 4 10 1 3 crlf solvable" \
           "2 5 7 1 2 nonl solvable" "2 3 12 1 4 solvable" "1 3 12 1 4 shelters=3 solvable" \
           "2 4 12 1 4 solvable" "1 7 21 1 3 solvable"; do
    for seed in 1 2 3; do
        set -- $cfg
        python3 gen-part1.py "$1" "$2" "$3" "$seed" "$4" "$5" $6 $7 > "$tmp/in.txt"
        both "random $cfg seed=$seed" "$tmp/in.txt" "$(python3 reference-part2.py < "$tmp/in.txt" 2>&1)"
    done
done
printf '#######\n#@.@.S#\n#######\n' > "$tmp/in.txt"
both "shared maze" "$tmp/in.txt" "error: two robots share a maze"
printf '#####\n#@..#\n#####\n' > "$tmp/in.txt"
check "no shelter" "$(python3 false.py solution-part2.f < "$tmp/in.txt")" \
      "error: the robots can never all reach a shelter"
echo "passed $pass, failed $fail"
[ $fail -eq 0 ]
