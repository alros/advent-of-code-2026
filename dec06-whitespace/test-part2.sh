#!/bin/sh
# Tests for solution-part2.ws: the example from the puzzle, then random grids
# whose answer is known by construction, also checked against reference-part2.py.
cd "$(dirname "$0")" || exit 1
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT

python3 wsasm.py solution-part2.wsa > "$tmp/asm.ws" || exit 1
cmp -s solution-part2.ws "$tmp/asm.ws" || { echo "solution-part2.ws is stale: run python3 wsasm.py solution-part2.wsa > solution-part2.ws"; exit 1; }

fail=0; pass=0
check() { # name got want
    if [ "$2" = "$3" ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL $1: got '$2' want '$3'"; fi
}
check "example" "$(./run-part2.sh 11,20 10,22 12,20 7 < examples-part1/example-6.txt)" "12,22"
check "example (target 6)" "$(./run-part2.sh 11,20 10,22 12,20 6 < examples-part1/example-6.txt)" "11,21"
check "example (no newline)" "$(./run-part2.sh 11,20 10,22 12,20 7 < examples-part1/example-no-newline-6.txt)" "12,22"
check "example (crlf)" "$(./run-part2.sh 11,20 10,22 12,20 7 < examples-part1/example-crlf-6.txt)" "12,22"
for n in 3 4 5 7 9 12 15 21; do
    for seed in 1 2 3; do
        set -- $(python3 gen-grid-part2.py $n $seed "$tmp/grid.txt")
        got=$(./run-part2.sh $1 $2 $3 $4 < "$tmp/grid.txt")
        check "grid n=$n seed=$seed ($1 $2 $3 $4)" "$got" "$5"
        check "reference n=$n seed=$seed" "$(python3 reference-part2.py $1 $2 $3 $4 < "$tmp/grid.txt")" "$5"
    done
done
echo "passed $pass, failed $fail"
[ $fail -eq 0 ]
