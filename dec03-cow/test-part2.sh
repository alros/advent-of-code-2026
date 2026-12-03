#!/bin/sh
# Builds everything and checks the part 2 COW program on the examples (expected count
# in the file name) and on random maps against reference-part2.py
set -e
cd "$(dirname "$0")"
cc -O2 -Wall -o cow cow.c
python3 gen-part2.py > squares-part2.cow
fail=0
for f in examples-part2/*.txt; do
    want=$(basename "$f" .txt | sed 's/[a-z]*$//')
    got=$(./cow squares-part2.cow < "$f")
    [ "$got" = "$want" ] && echo "ok   $f $got" || { echo "FAIL $f got $got want $want"; fail=1; }
done
tmp=$(mktemp)
for seed in $(seq 1 ${RANDOM_TESTS:-30}); do
    python3 -c "
import random
r = random.Random($seed)
w, h, p = r.randint(1, 24), r.randint(1, 24), r.random()
print('\n'.join(''.join('#' if r.random() < p else '.' for _ in range(w)) for _ in range(h)))
" > "$tmp"
    got=$(./cow squares-part2.cow < "$tmp")
    want=$(python3 reference-part2.py < "$tmp")
    [ "$got" = "$want" ] || { echo "FAIL random seed $seed got $got want $want"; cat "$tmp"; fail=1; }
done
rm -f "$tmp"
[ $fail = 0 ] && echo "all tests passed"
exit $fail
