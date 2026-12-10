#!/bin/sh
# Tests for solution-part1.f: the examples (expected answer after the last '-' in the file name,
# also with CRLF and without the final newline), random multi-region inputs checked against
# reference-part1.py, and the error reports for mazes with cycles or unpaired robots.  ~1 min.
cd "$(dirname "$0")" || exit 1
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT

run() { python3 false.py solution-part1.f < "$1"; }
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
# REGIONS CELLS_H CELLS_W ROBOTS STRIPS [crlf|nonl]
for cfg in "1 1 1 1 1" "3 1 5 1 1" "4 5 1 1 1" "5 3 6 1 3" "5 4 8 3 2" "10 6 12 2 4 crlf" \
           "6 10 10 5 1 nonl" "3 20 15 8 3" "1 40 40 30 1" "40 4 9 1 3"; do
    for seed in 1 2 3; do
        set -- $cfg
        python3 gen-part1.py "$1" "$2" "$3" "$seed" "$4" "$5" $6 > "$tmp/in.txt"
        check "random $cfg seed=$seed" "$(run "$tmp/in.txt")" "$(python3 reference-part1.py < "$tmp/in.txt")"
    done
done
for seed in 1 2 3; do
    python3 gen-part1.py 2 6 8 "$seed" 2 1 cycles > "$tmp/in.txt"
    check "cycles seed=$seed" "$(run "$tmp/in.txt")" "error: a maze has a cycle"
done
printf '#####\n#@.S#\n#####\n\n#######\n#@.#.S#\n#######\n' > "$tmp/in.txt"
check "unpaired" "$(run "$tmp/in.txt")" "error: robots and shelters do not pair up"
echo "passed $pass, failed $fail"
[ $fail -eq 0 ]
