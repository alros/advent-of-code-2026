#!/bin/sh
# Tests for solution-part1.c: the example (expected answer after the last '-' in the file name,
# also as CRLF and without the final newline), the example at small depths against the brute-force
# reference-part1.py, random inputs (any number of rooms, map sizes, openings anywhere on the
# border) against the reference, and the tree against the readable plain-part1.c at larger depths.
cd "$(dirname "$0")" || exit 1
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT
fail=0; pass=0
check() { # name got want
    if [ "$2" = "$3" ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL $1: got '$2' want '$3'"; fi
}
python3 shape.py compact-part1.c > "$tmp/tree.c"
check "solution-part1.c is shape.py's output" "$(cmp -s "$tmp/tree.c" solution-part1.c && echo same)" same
cc -O2 -w -o solution-part1 solution-part1.c || exit 1
cc -O2 -w -o plain-part1 plain-part1.c || exit 1
for f in examples-part1/*.txt; do
    want=$(basename "$f" .txt); want=${want##*-}
    check "$f" "$(./solution-part1 < "$f")" "$want"
    sed 's/$/\r/' "$f" > "$tmp/crlf.txt"
    check "$f crlf" "$(./solution-part1 < "$tmp/crlf.txt")" "$want"
    printf '%s' "$(cat "$f")" > "$tmp/nonl.txt"
    check "$f no final newline" "$(./solution-part1 < "$tmp/nonl.txt")" "$want"
    for k in 0 1 2 3 4; do
        check "$f K=$k" "$(./solution-part1 $k < "$f")" "$(python3 reference-part1.py "$f" -k $k)"
    done
done
# SEED [LETTERS N M WALL%] (empty = random), checked for K = 0..3 against brute force
for seed in $(seq 1 60); do
    python3 gen-part1.py $seed > "$tmp/in.txt"
    for k in 0 1 2 3; do
        check "random $seed K=$k" "$(./solution-part1 $k < "$tmp/in.txt")" "$(python3 reference-part1.py "$tmp/in.txt" -k $k)"
    done
done
for cfg in "101 6 2 7 30" "102 1 3 3 20" "103 8 2 6 35" "104 3 4 2 25" "105 5 3 5 45"; do
    set -- $cfg
    python3 gen-part1.py $cfg > "$tmp/in.txt"
    k=3; [ "$3" = 2 ] && k=5
    check "random $cfg K=$k" "$(./solution-part1 $k < "$tmp/in.txt")" "$(python3 reference-part1.py "$tmp/in.txt" -k $k)"
done
# larger depths (K=7: up to 10935 cells a side): tree vs readable version
for seed in 201 202 203 204 205 206; do
    python3 gen-part1.py $seed 4 3 5 30 > "$tmp/in.txt"
    check "deep $seed" "$(./solution-part1 7 < "$tmp/in.txt")" "$(./plain-part1 7 < "$tmp/in.txt")"
done
echo "passed $pass, failed $fail"
[ $fail -eq 0 ]
