#!/bin/sh
# usage: ./solution-part1.sh [input-file [K]]     (default: input.txt, K = 9)
# Chef only reads numbers: the kitchen gets K, then every byte of the input as a number, then 0.
cd "$(dirname "$0")" || exit 1
[ chef -nt chef.c ] || cc -O2 -o chef chef.c || exit 1
in="${1:-input.txt}"
case "$in" in /*) ;; *) in="$OLDPWD/$in" ;; esac
[ -f "$in" ] || in="${1:-input.txt}"
{ echo "${2:-9}"; od -An -v -tu1 < "$in"; echo 0; } | ./chef solution-part1.chef
