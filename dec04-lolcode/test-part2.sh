#!/bin/sh
# Checks the LOLCODE program on the examples (expected answer in the file name)
# and on random inputs: the lines are joined and checked with the brute-force
# reference-part1.py (which is part 2 on a single line)
cd "$(dirname "$0")"
fail=0
for f in examples-part2/*.txt; do
    want=$(basename "$f" .txt | sed 's/[a-z]*$//')
    got=$(python3 lol.py solution-part2.lol < "$f")
    [ "$got" = "$want" ] && echo "ok   $f $got" || { echo "FAIL $f got $got want $want"; fail=1; }
done
tmp=$(mktemp)
for seed in $(seq 1 ${RANDOM_TESTS:-40}); do
    # even seeds: one short pattern spread over many lines (small answer, long code)
    # odd seeds: short unrelated lines (answer can be the whole length)
    python3 -c "
import random
r = random.Random($seed)
if $seed % 2 == 0:
    p = ''.join(r.choice('roygbv') for _ in range(r.randint(1, 4)))
    q = r.random()
    code = ''.join('?' if r.random() < q else p[i % len(p)] for i in range(r.randint(1, 40)))
else:
    code = ''.join(r.choice('roygbv???') for _ in range(r.randint(1, 7)))
while code:
    k = r.randint(1, 8)
    print(code[:k])
    code = code[k:]
" > "$tmp"
    got=$(python3 lol.py solution-part2.lol < "$tmp")
    want=$(tr -d '\n' < "$tmp" | python3 reference-part1.py)
    [ "$got" = "$want" ] || { echo "FAIL random seed $seed got $got want $want"; cat "$tmp"; fail=1; }
done
rm -f "$tmp"
[ $fail = 0 ] && echo "all tests passed"
exit $fail
