#!/bin/sh
# Tests for plot-part2.png: its output must be byte-identical to
# plot-reference-part2.py on the examples and on random inputs with duplicate
# definitions, missing definitions and overlapping labels.
# Also fails if plot-part2.png is stale with respect to plot-part2.pal.
cd "$(dirname "$0")" || exit 1
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT

python3 pietc.py --profile plot-profile-part2.txt plot-part2.pal "$tmp/plot.png" 2>/dev/null || exit 1
cmp -s plot-part2.png "$tmp/plot.png" || {
    echo "plot-part2.png is stale: run python3 pietc.py --profile plot-profile-part2.txt plot-part2.pal plot-part2.png"
    exit 1
}

fail=0; pass=0
check() { # name input
    python3 piet.py plot-part2.png < "$2" > "$tmp/got.txt"
    python3 plot-reference-part2.py < "$2" > "$tmp/want.txt"
    if cmp -s "$tmp/got.txt" "$tmp/want.txt"; then pass=$((pass+1)); else
        fail=$((fail+1)); echo "FAIL $1"; diff "$tmp/got.txt" "$tmp/want.txt" | head -5; fi
}
for f in examples-part1/example-crlf-*.txt examples-part2/example-no-newline-*.txt; do
    check "$f" "$f"
done
printf 'A is +1,+1 from B\n' > "$tmp/none.txt"
check "nothing placeable" "$tmp/none.txt"
for n in 1 3 10 40 150; do
    for seed in 1 2; do
        python3 gen-plot-part2.py $n $seed 60 > "$tmp/in.txt"
        check "random n=$n seed=$seed" "$tmp/in.txt"
    done
done
echo "passed $pass, failed $fail"
[ $fail -eq 0 ]
