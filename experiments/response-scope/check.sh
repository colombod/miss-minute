#!/bin/sh
set -eu
d=.private/response-scope
s=experiments/response-scope
mkdir -p "$d"
test ! -e "$d/once.lock"
.private/lean-4.36.0-darwin_aarch64/bin/lean contracts/ResponseScope.lean
set -- -std=c++17 -ffp-contract=off -I.private/residual -Iexperiments/paired-intent -Ifirmware/main -Iexperiments/temporal-echo -Wall -Wextra -Werror
clang++ "$@" -fsanitize=address,undefined "$s/test.cpp" -o "$d/test"
"$d/test"
clang++ "$@" -O3 -DGUARD_TARGET -c "$s/stream.cpp" -o "$d/entry.o"
clang++ "$@" -O3 -dynamiclib "$s/stream.cpp" -o "$d/compare.dylib"
