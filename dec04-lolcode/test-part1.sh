#!/bin/sh
# Checks the LOLCODE program on the examples (expected answer in the file name)
# and on random codes against the brute-force reference-part1.py
cd "$(dirname "$0")"
fail=0
for f in examples-part1/*.txt; do
    want=$(basename "$f" .txt | sed 's/[a-z]*$//')
    got=$(python3 lol.py solution-part1.lol < "$f")
    [ "$got" = "$want" ] && echo "ok   $f $got" || { echo "FAIL $f got $got want $want"; fail=1; }
done
tmp=$(mktemp)
for seed in $(seq 1 ${RANDOM_TESTS:-40}); do
    python3 -c "
import random
r = random.Random($seed)
for _ in range(r.randint(1, 5)):
    p = ''.join(r.choice('roygbv') for _ in range(r.randint(1, 4)))
    n, q = r.randint(1, 9), r.random()
    print(''.join('?' if r.random() < q else p[i % len(p)] for i in range(n)))
" > "$tmp"
    got=$(python3 lol.py solution-part1.lol < "$tmp")
    want=$(python3 reference-part1.py < "$tmp")
    [ "$got" = "$want" ] || { echo "FAIL random seed $seed got $got want $want"; cat "$tmp"; fail=1; }
done
rm -f "$tmp"
[ $fail = 0 ] && echo "all tests passed"
exit $fail
