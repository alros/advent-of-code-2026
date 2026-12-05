#!/bin/sh
# Checks the Befunge program on the examples (expected answer in the file name)
# and on random button sets against the brute-force reference-part2.py
cd "$(dirname "$0")"
[ befunge -nt befunge.c ] || cc -O2 -o befunge befunge.c || exit 1
fail=0
for f in examples-part2/*.txt; do
    want=$(basename "$f" .txt | sed 's/[a-z]*$//')
    got=$(./befunge solution-part2.bf < "$f" | tr -d ' ')
    [ "$got" = "$want" ] && echo "ok   $f $got" || { echo "FAIL $f got $got want $want"; fail=1; }
done
tmp=$(mktemp)
for seed in $(seq 1 ${RANDOM_TESTS:-100}); do
    python3 -c "
import random
r = random.Random($seed)
kinds = [lambda: str(r.randint(0, 9)), lambda: '*' + str(r.randint(0, 120)),
         lambda: '/' + str(r.randint(1, 120)), lambda: '%d->%d' % (r.randint(0, 9), r.randint(0, 9)),
         lambda: 'oct', lambda: 'bksp']
print(' '.join('[%s]' % r.choice(kinds)() for _ in range(r.randint(1, 15))))
" > "$tmp"
    got=$(./befunge solution-part2.bf < "$tmp" | tr -d ' ')
    want=$(python3 reference-part2.py < "$tmp")
    [ "$got" = "$want" ] || { echo "FAIL random seed $seed got $got want $want"; cat "$tmp"; fail=1; }
done
rm -f "$tmp"
[ $fail = 0 ] && echo "all tests passed"
exit $fail
