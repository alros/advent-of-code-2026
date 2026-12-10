#!/bin/sh
# Validates the method on small multi-robot mazes: the collision-aware exhaustive search
# (reference-part1.py --exhaustive, which asserts it equals the assignment cost) and the FALSE
# program must agree.  ~1 min.
cd "$(dirname "$0")" || exit 1
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT
pass=0; fail=0
for seed in 1 2 3 4 5 6 7 8 9 10 11 12; do
    for cfg in "2 4 2 1" "3 3 3 1" "2 5 2 2" "3 4 4 2" "2 3 3 1" "2 6 3 1"; do
        set -- $cfg
        python3 gen-part1.py 1 "$1" "$2" "$seed" "$3" "$4" > "$tmp/in.txt"
        if a=$(python3 reference-part1.py --exhaustive < "$tmp/in.txt" 2>/dev/null); then
            b=$(python3 false.py solution-part1.f < "$tmp/in.txt")
            if [ "$a" = "$b" ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL $cfg seed=$seed: $a vs $b"; fi
        else
            fail=$((fail+1)); echo "FAIL exhaustive != assignment: $cfg seed=$seed"
        fi
    done
done
echo "passed $pass, failed $fail"
[ $fail -eq 0 ]
