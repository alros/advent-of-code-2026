#!/bin/sh
# Tests for solution-part2.i: the examples (expected answer after the last '-' in the file
# name, also with CRLF and without the final newline) plus random single-circuit boards,
# checked against reference-part2.py --rules-only (the INTERCAL program applies the rules
# only, so the comparison also holds on boards that the rules cannot finish).
cd "$(dirname "$0")" || exit 1
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT

run() { python3 intercal.py solution-part2.i < "$1"; }
fail=0; pass=0; skip=0
check() { # name got want
    if [ "$2" = "$3" ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL $1: got '$2' want '$3'"; fi
}
for f in examples-part2/*.txt; do
    want=$(basename "$f" .txt); want=${want##*-}
    check "$f" "$(run "$f")" "$want"
    sed 's/$/\r/' "$f" > "$tmp/crlf.txt"
    check "$f crlf" "$(run "$tmp/crlf.txt")" "$want"
    printf '%s' "$(cat "$f")" > "$tmp/nonl.txt"
    check "$f no final newline" "$(run "$tmp/nonl.txt")" "$want"
done
printf 'F-7\n|#|\nL-J\n' > "$tmp/square.txt"
check "3x3 square" "$(run "$tmp/square.txt")" 50104
for size in "2 2" "4 6" "10 10" "16 24" "40 40"; do
    for seed in 1 2; do
        for opt in "20" "50" "70 crlf" "85 nonl"; do
            python3 gen-part1.py $size $seed $opt single > "$tmp/in.txt" 2>/dev/null || { skip=$((skip+1)); continue; }
            check "random $size seed=$seed $opt" "$(run "$tmp/in.txt")" \
                  "$(python3 reference-part2.py --rules-only < "$tmp/in.txt" 2>/dev/null)"
        done
    done
done
echo "passed $pass, failed $fail, skipped $skip (generator could not make one circuit)"
[ $fail -eq 0 ]
