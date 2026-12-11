#!/bin/sh
# Tests for solution-part2.t: the example (also as CRLF / without the final newline), edge cases,
# random programs checked against reference-part2.py (whose backwards search is itself checked
# by brute force on a few), and programs run with the classic random rule order (-m random,
# several seeds) and with -m rightmost; then the C interpreter (thue.c, used by
# solution-part2.sh) on the same edge cases and on larger programs.  ~3-4 min.
cd "$(dirname "$0")" || exit 1
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT
fail=0; pass=0
check() { # name got want
    if [ "$2" = "$3" ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL $1: got '$2' want '$3'"; fi
}
run() { python3 thue.py $2 solution-part2.t < "$1"; }
for f in examples-part2/*.txt; do
    want=$(basename "$f" .txt); want=${want##*-}
    check "$f" "$(run "$f")" "$want"
    sed 's/$/\r/' "$f" > "$tmp/crlf.txt"
    check "$f crlf" "$(run "$tmp/crlf.txt")" "$want"
    printf '%s' "$(cat "$f")" > "$tmp/nonl.txt"
    check "$f no final newline" "$(run "$tmp/nonl.txt")" "$want"
    check "$f brute force" "$(python3 reference-part2.py --brute -20000 20000 < "$f")" "$want"
    for s in 1 2 3; do check "$f random order seed=$s" "$(run "$f" "-m random -s $s")" "$want"; done
    check "$f rightmost" "$(run "$f" "-m rightmost")" "$want"
done
cc -O2 -o thue thue.c || exit 1
edge() { # want lines...
    want=$1; shift
    printf '%s\n' "$@" > "$tmp/e.txt"
    check "edge $*" "$(run "$tmp/e.txt")" "$want"
    check "edge $* (C)" "$(./thue solution-part2.t < "$tmp/e.txt")" "$want"
    check "edge $* (reference)" "$(python3 reference-part2.py < "$tmp/e.txt")" "$want"
    check "edge $* (random order)" "$(run "$tmp/e.txt" "-m random -s 5")" "$want"
}
edge 1 5
edge 1 -5
edge 1 0 "acc = 0 - acc"
edge 1 0 "acc = acc + 0"
edge 1 5 "acc = 10 - acc if acc > 5"
edge 0 7 "acc = 10 - acc if acc > 5"
edge 2 2 "acc = 10 - acc if acc > 5"
edge 0 -3 "acc = acc + -5 if acc < 0"
edge 1 -7 "acc = acc + -5 if acc < 0"
edge 1 4 "acc = acc + -5 if acc < 0"
edge 2 -5 "acc = -3 - acc if acc > -2"
edge 0 0 "acc = -3 - acc if acc > -2"
edge 1 1000 "acc = acc + 1"
edge 1 -1000 "acc = 1 - acc"
edge 4 9 "acc = acc + 1 if acc < 9" "acc = acc + 1 if acc < 9" "acc = acc + 1 if acc < 9"
edge 1 100 "acc = acc + 1 if acc > 100" "acc = acc + 1 if acc > 100"
edge 0 101 "acc = acc + 1 if acc > 100"
edge 1 3 "acc = acc + 5" "" "acc = acc + 100"
edge 1 123456789012345678901234567890 "acc = acc + 123456789012345678901234567889"
edge 2 " 2 " "acc  =  14 -  acc   if acc>  3 "
# SEED LINES MAXDIGITS [crlf|nonl|spaces|far]
for cfg in "1 5 1" "2 10 2" "3 15 3" "4 20 3" "5 25 4" "6 30 4" "7 12 6" "8 20 3 crlf" \
           "9 20 3 nonl" "10 20 3 spaces" "11 20 3 far" "12 30 2 far" "13 40 3" "14 25 12"; do
    set -- $cfg
    python3 gen-part2.py "$1" "$2" "$3" $4 > "$tmp/in.txt"
    check "random $cfg" "$(run "$tmp/in.txt")" "$(python3 reference-part2.py < "$tmp/in.txt")"
done
for seed in 31 32 33; do
    python3 gen-part2.py "$seed" 15 3 > "$tmp/in.txt"
    check "brute force $seed" "$(python3 reference-part2.py --brute -100000 100000 < "$tmp/in.txt")" \
        "$(python3 reference-part2.py < "$tmp/in.txt")"
done
for cfg in "41 5 2" "42 10 3" "43 20 3" "44 30 4" "45 15 2 far"; do
    set -- $cfg
    seed=$1
    python3 gen-part2.py "$1" "$2" "$3" $4 > "$tmp/in.txt"
    want=$(python3 reference-part2.py < "$tmp/in.txt")
    check "random order $seed" "$(run "$tmp/in.txt" "-m random -s $seed")" "$want"
    check "rightmost $seed" "$(run "$tmp/in.txt" "-m rightmost")" "$want"
done
for cfg in "51 200 6" "52 400 10" "55 300 14 far"; do
    set -- $cfg
    python3 gen-part2.py "$1" "$2" "$3" $4 > "$tmp/in.txt"
    check "C random $cfg" "$(./thue solution-part2.t < "$tmp/in.txt")" "$(python3 reference-part2.py < "$tmp/in.txt")"
done
tail -n +2 examples-part2/example1-40.txt > "$tmp/lines.txt"
check "solution-part2.sh with target" "$(./solution-part2.sh "$tmp/lines.txt" 2026)" 40
echo "passed $pass, failed $fail"
[ $fail -eq 0 ]
