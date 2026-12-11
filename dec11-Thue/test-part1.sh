#!/bin/sh
# Tests for solution-part1.t: the example (expected answer after the last '-' in the file name,
# also as CRLF and without the final newline), hand-picked edge cases, random inputs checked
# against reference-part1.py, and some runs with the classic random rule order (-m random) and
# with -m rightmost to check that the result does not depend on the order rules are applied.
cd "$(dirname "$0")" || exit 1
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT
fail=0; pass=0
check() { # name got want
    if [ "$2" = "$3" ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL $1: got '$2' want '$3'"; fi
}
run() { python3 thue.py $2 solution-part1.t < "$1"; }
for f in examples-part1/*.txt; do
    want=$(basename "$f" .txt); want=${want##*-}
    check "$f" "$(run "$f")" "$want"
    sed 's/$/\r/' "$f" > "$tmp/crlf.txt"
    check "$f crlf" "$(run "$tmp/crlf.txt")" "$want"
    printf '%s' "$(cat "$f")" > "$tmp/nonl.txt"
    check "$f no final newline" "$(run "$tmp/nonl.txt")" "$want"
    for s in 1 2 3; do check "$f random order seed=$s" "$(run "$f" "-m random -s $s")" "$want"; done
    check "$f rightmost" "$(run "$f" "-m rightmost")" "$want"
done
edge() { # want lines...
    want=$1; shift
    printf '%s\n' "$@" > "$tmp/e.txt"
    check "edge $*" "$(run "$tmp/e.txt")" "$want"
    check "edge $* (random order)" "$(run "$tmp/e.txt" "-m random -s 7")" "$want"
}
edge 0 0
edge 0 "-0"
edge 7 7
edge -7 -7
edge 0 5 "acc = acc + -5"
edge -1 9 "acc = acc + -10"
edge 1 -9 "acc = acc + 10"
edge 1000 999 "acc = acc + 1"
edge -1000 -999 "acc = acc + -1"
edge 9 1 "acc = 10 - acc"
edge -11 1 "acc = -10 - acc"
edge 0 100 "acc = 100 - acc"
edge 123456789012345678901234567890 1 "acc = acc + 123456789012345678901234567889"
edge 5 5 "acc = acc + 1 if acc < 5"
edge 6 5 "acc = acc + 1 if acc < 6"
edge 5 5 "acc = acc + 1 if acc > 5"
edge 6 5 "acc = acc + 1 if acc > 4"
edge -4 -5 "acc = acc + 1 if acc < -4"
edge -5 -5 "acc = acc + 1 if acc > -4"
edge 3 3 "acc = 7 - acc if acc < -100"
edge 2 5 "acc = 7 - acc if acc > -100"
edge 8 3 "acc = acc + 5" "" "acc = acc + 100"
edge 42 "  42" "acc=acc+0" "acc   =   acc + 0   if   acc > 41"
# SEED LINES MAXDIGITS [crlf|nonl|spaces]
for cfg in "1 10 1" "2 20 2" "3 30 4" "4 50 4" "5 50 6" "6 40 4 crlf" "7 40 4 nonl" "8 40 4 spaces" \
           "9 100 4" "10 200 5" "11 20 12" "12 300 3"; do
    set -- $cfg
    python3 gen-part1.py "$1" "$2" "$3" $4 > "$tmp/in.txt"
    check "random $cfg" "$(run "$tmp/in.txt")" "$(python3 reference-part1.py < "$tmp/in.txt")"
done
for seed in 21 22 23 24; do
    python3 gen-part1.py "$seed" 25 3 > "$tmp/in.txt"
    check "random order $seed" "$(run "$tmp/in.txt" "-m random -s $seed")" "$(python3 reference-part1.py < "$tmp/in.txt")"
    check "rightmost $seed" "$(run "$tmp/in.txt" "-m rightmost")" "$(python3 reference-part1.py < "$tmp/in.txt")"
done
echo "passed $pass, failed $fail"
[ $fail -eq 0 ]
