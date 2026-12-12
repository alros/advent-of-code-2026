#!/bin/sh
# Tests for solution-part1.chef:
#  - the generated recipe is gen-solution-part1.py's output;
#  - the two interpreters (chef.c and chef.py) agree on tests/features.chef;
#  - the example (answer after the last '-' in the file name), also as CRLF and without the final
#    newline, and at K = 1..4 against the brute force ../dec12-c/reference-part1.py;
#  - chef.py runs the recipe on the example with the same result as chef.c;
#  - random inputs (gen-part1.py: blocks open only at the middles) against the brute force for
#    K = 1, 2, the C solution ../dec12-c/plain-part1 for K = 3 and the middle-port Dijkstra
#    reference-part1.py for K = 6, 9;
#  - input.txt, if present, against the C solution and reference-part1.py (K = 1, 2, 9) and the
#    brute force (K = 1).
cd "$(dirname "$0")" || exit 1
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT
fail=0; pass=0
check() { # name got want
    if [ "$2" = "$3" ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL $1: got '$2' want '$3'"; fi
}
ref=../dec12-c/reference-part1.py
cc -O2 -Wall -o chef chef.c || exit 1
cc -O2 -w -o "$tmp/plain" ../dec12-c/plain-part1.c || exit 1
python3 gen-solution-part1.py > "$tmp/gen.chef"
check "solution-part1.chef is the generator's output" "$(cmp -s "$tmp/gen.chef" solution-part1.chef && echo same)" same
echo "4 5 6" > "$tmp/feat.in"
check "chef.c = chef.py on tests/features.chef" "$(./chef tests/features.chef < "$tmp/feat.in")" \
      "$(python3 chef.py tests/features.chef < "$tmp/feat.in")"
for f in examples-part1/*.txt; do
    want=$(basename "$f" .txt); want=${want##*-}
    check "$f" "$(./solution-part1.sh "$f")" "$want"
    sed 's/$/\r/' "$f" > "$tmp/crlf.txt"
    check "$f crlf" "$(./solution-part1.sh "$tmp/crlf.txt")" "$want"
    printf '%s' "$(cat "$f")" > "$tmp/nonl.txt"
    check "$f no final newline" "$(./solution-part1.sh "$tmp/nonl.txt")" "$want"
    for k in 1 2 3 4; do
        check "$f K=$k" "$(./solution-part1.sh "$f" $k)" "$(python3 $ref "$f" -k $k)"
    done
    { echo 9; od -An -v -tu1 < "$f"; echo 0; } > "$tmp/nums"
    check "$f with chef.py" "$(python3 chef.py solution-part1.chef < "$tmp/nums")" "$want"
done
for seed in $(seq 1 40); do
    python3 gen-part1.py $seed > "$tmp/in.txt"
    for k in 1 2; do
        check "seed $seed K=$k" "$(./solution-part1.sh "$tmp/in.txt" $k)" "$(python3 $ref "$tmp/in.txt" -k $k)"
    done
    check "seed $seed K=3" "$(./solution-part1.sh "$tmp/in.txt" 3)" "$("$tmp/plain" 3 < "$tmp/in.txt")"
    for k in 6 9; do
        check "seed $seed K=$k" "$(./solution-part1.sh "$tmp/in.txt" $k)" "$(python3 reference-part1.py "$tmp/in.txt" -k $k)"
    done
done
# bigger maps: SEED ROOMS N M WALL%
for cfg in "101 12 7 9 30" "102 20 9 11 45" "103 8 5 13 55"; do
    python3 gen-part1.py $cfg > "$tmp/in.txt"
    check "gen $cfg K=1" "$(./solution-part1.sh "$tmp/in.txt" 1)" "$(python3 $ref "$tmp/in.txt" -k 1)"
    check "gen $cfg K=3" "$(./solution-part1.sh "$tmp/in.txt" 3)" "$("$tmp/plain" 3 < "$tmp/in.txt")"
    check "gen $cfg K=9" "$(./solution-part1.sh "$tmp/in.txt" 9)" "$(python3 reference-part1.py "$tmp/in.txt" -k 9)"
done
if [ -f input.txt ]; then
    for k in 1 2 9; do
        got=$(./solution-part1.sh input.txt $k)
        check "input.txt K=$k" "$got" "$("$tmp/plain" $k < input.txt)"
        check "input.txt K=$k reference" "$got" "$(python3 reference-part1.py input.txt -k $k)"
    done
    check "input.txt K=1 brute force" "$(./solution-part1.sh input.txt 1)" "$(python3 $ref input.txt -k 1)"
fi
echo "$pass passed, $fail failed"
[ $fail = 0 ]
