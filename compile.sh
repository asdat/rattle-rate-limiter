#!/bin/sh
set -eu
mkdir -p build
sed '/^#\[total\]$/d; /^    ensures .*}$/d' limiter/src/lib.rt > build/limiter.rs
rustc --edition 2024 --crate-type lib -C overflow-checks=yes --emit mir build/limiter.rs -o build/limiter.mir
