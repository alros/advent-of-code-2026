#!/bin/sh
# Tests for solution-generic.png against reference-generic.py (exact Gauss-Jordan):
# the part 1 / part 2 examples (several targets), random puzzles with random targets,
# and targets that can only be located by combining lines (simple propagation fails).
# Also fails if solution-generic.png is stale with respect to solution-generic.pal.
cd "$(dirname "$0")" || exit 1
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT

python3 pietc.py --profile profile-generic.txt --max-height 100 --hot-height 200 --decorate --codel 8 solution-generic.pal "$tmp/sol.png" 2>/dev/null || exit 1
cmp -s solution-generic.png "$tmp/sol.png" || {
    echo "solution-generic.png is stale: run python3 pietc.py --profile profile-generic.txt --max-height 100 --hot-height 200 --decorate --codel 8 solution-generic.pal solution-generic.png"
    exit 1
}

fail=0; pass=0
check() { # name target puzzle-file
    got=$(./solution-generic.sh "$2" "$3")
    want=$(python3 reference-generic.py "$2" < "$3")
    if [ "$got" = "$want" ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL $1 ($2): got '$got' want '$want'"; fi
}
for f in examples-part1/*.txt; do
    for t in SHOVEL C G A; do check "$f" $t "$f"; done
done
for f in examples-generic/*.txt; do
    for t in X XX H; do check "$f" $t "$f"; done
done
gen() { # n seed [target] -> $tmp/in.txt (puzzle only), prints the target
    python3 gen-generic.py "$@" > "$tmp/gen.txt"
    tail -n +2 "$tmp/gen.txt" > "$tmp/in.txt"
    head -1 "$tmp/gen.txt"
}
for n in 1 5 20 60 150; do
    for seed in 1 2 3; do
        t=$(gen $n $seed); check "random n=$n seed=$seed" "$t" "$tmp/in.txt"
    done
done
# located only by combining lines
for case in "40 3 BGNJT" "40 3 EWB" "40 3 F" "40 3 JDC" "40 6 XGM" "150 2 LLOFY"; do
    set -- $case
    t=$(gen $1 $2 $3); check "coupled n=$1 seed=$2" "$t" "$tmp/in.txt"
done
echo "passed $pass, failed $fail"
[ $fail -eq 0 ]
