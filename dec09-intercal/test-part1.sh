#!/bin/sh
# Tests for solution-part1.i: the examples (expected answer after the last '-' in the file
# name, also with CRLF and without the final newline) plus random boards checked against
# reference-part1.py.
cd "$(dirname "$0")" || exit 1
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT

run() { python3 intercal.py solution-part1.i < "$1"; }
fail=0; pass=0
check() { # name got want
    if [ "$2" = "$3" ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL $1: got '$2' want '$3'"; fi
}
for f in examples-part1/*.txt; do
    want=$(basename "$f" .txt); want=${want##*-}
    check "$f" "$(run "$f")" "$want"
    sed 's/$/\r/' "$f" > "$tmp/crlf.txt"
    check "$f crlf" "$(run "$tmp/crlf.txt")" "$want"
    printf '%s' "$(cat "$f")" > "$tmp/nonl.txt"
    check "$f no final newline" "$(run "$tmp/nonl.txt")" "$want"
done
for size in "1 1" "1 7" "9 1" "2 2" "5 8" "13 17" "30 41" "64 64"; do
    for seed in 1 2; do
        for opt in "20" "50" "80 crlf" "65 nonl" "0 chaos"; do
            python3 gen-part1.py $size $seed $opt > "$tmp/in.txt"
            check "random $size seed=$seed $opt" "$(run "$tmp/in.txt")" \
                  "$(python3 reference-part1.py < "$tmp/in.txt")"
        done
    done
done
echo "passed $pass, failed $fail"
[ $fail -eq 0 ]
