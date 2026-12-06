#!/bin/sh
# Tests for solution-part1.ws: examples (expected answer after the last '-' in
# the file name) plus random grids checked against reference-part1.py.
cd "$(dirname "$0")" || exit 1
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT

python3 wsasm.py solution-part1.wsa > "$tmp/asm.ws" || exit 1
cmp -s solution-part1.ws "$tmp/asm.ws" || { echo "solution-part1.ws is stale: run python3 wsasm.py solution-part1.wsa > solution-part1.ws"; exit 1; }

fail=0; pass=0
check() { # name got want
    if [ "$2" = "$3" ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL $1: got '$2' want '$3'"; fi
}
for f in examples-part1/*.txt; do
    want=$(basename "$f" .txt); want=${want##*-}
    check "$f" "$(python3 ws.py solution-part1.ws < "$f")" "$want"
done
for n in 3 5 7 9 11 15 21; do
    for seed in 1 2 3; do
        python3 gen-grid.py $n $seed > "$tmp/grid.txt"
        check "grid n=$n seed=$seed" "$(python3 ws.py solution-part1.ws < "$tmp/grid.txt")" "$(python3 reference-part1.py < "$tmp/grid.txt")"
    done
done
echo "passed $pass, failed $fail"
[ $fail -eq 0 ]
