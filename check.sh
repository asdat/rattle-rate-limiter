#!/bin/sh
set -eu
cd "$(dirname "$0")"
./compile.sh
rustc --edition 2024 -C overflow-checks=yes tests/reference.rs -o build/reference
build/reference
"${PYTHON:-python3}" proof/verify.py
rustc --edition 2024 -C overflow-checks=yes replay.rs -o build/replay
build/replay 10 < tests/team.txt > build/team.out
build/replay 18446744073709551615 < tests/limits.txt > build/limits.out
for name in team limits; do
    diff -u "tests/$name.expected" "build/$name.out"
    echo "$name replay passed"
done
"${PYTHON:-python3}" tests/mutations.py
