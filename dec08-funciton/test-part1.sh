#!/bin/sh
# Tests for solution-part1.fnc: the examples (expected answer after the last '-'
# in the file name) plus random puzzles checked against reference-part1.py.
cd "$(dirname "$0")" || exit 1
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT

run() { python3 funciton.py lib solution-part1.fnc < "$1"; }
fail=0; pass=0
check() { # name got want
    if [ "$2" = "$3" ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL $1: got '$2' want '$3'"; fi
}
for f in examples-part1/*.txt; do
    want=$(basename "$f" .txt); want=${want##*-}
    check "$f" "$(run "$f")" "$want"
done
for maxstart in 10 50 200 600; do
    for seed in 1 2 3; do
        for style in "" crlf nonl; do
            python3 gen-part1.py $maxstart $seed $style > "$tmp/in.txt"
            check "random maxstart=$maxstart seed=$seed $style" "$(run "$tmp/in.txt")" \
                  "$(python3 reference-part1.py < "$tmp/in.txt")"
        done
    done
done
echo "passed $pass, failed $fail"
[ $fail -eq 0 ]
