#!/bin/sh
# Tests for solution-part1.png: examples (expected answer after the last '-' in
# the file name) plus random puzzles checked against reference-part1.py.
# Also fails if solution-part1.png is stale with respect to solution-part1.pal.
cd "$(dirname "$0")" || exit 1
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT

python3 pietc.py --profile profile-part1.txt solution-part1.pal "$tmp/sol.png" 2>/dev/null || exit 1
cmp -s solution-part1.png "$tmp/sol.png" || {
    echo "solution-part1.png is stale: run python3 pietc.py --profile profile-part1.txt solution-part1.pal solution-part1.png"
    exit 1
}

fail=0; pass=0
check() { # name got want
    if [ "$2" = "$3" ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL $1: got '$2' want '$3'"; fi
}
for f in examples-part1/*.txt; do
    want=$(basename "$f" .txt); want=${want##*-}
    check "$f" "$(python3 piet.py solution-part1.png < "$f")" "$want"
done
for n in 1 2 5 10 30 100 400; do
    for seed in 1 2 3; do
        python3 gen-part1.py $n $seed > "$tmp/in.txt"
        check "random n=$n seed=$seed" "$(python3 piet.py solution-part1.png < "$tmp/in.txt")" \
              "$(python3 reference-part1.py < "$tmp/in.txt")"
    done
done
printf 'SHOVEL is between Q and R\nR is at 1,1\n' > "$tmp/in.txt"
check "undefined dependency" "$(python3 piet.py solution-part1.png < "$tmp/in.txt")" \
      "cannot locate SHOVEL: it depends on the undefined node Q"
echo "passed $pass, failed $fail"
[ $fail -eq 0 ]
