#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
d=.private/temporal-echo
s=experiments/temporal-echo
mkdir -p "$d"
.private/lean-4.36.0-darwin_aarch64/bin/lean contracts/TemporalEcho.lean
set -- -std=c++17 -ffp-contract=off -Wall -Wextra -Werror -I.private/residual -Iexperiments/paired-intent -Ifirmware/main
clang++ "$@" -O1 -fsanitize=address,undefined -fno-sanitize-recover=all "$s/test.cpp" -o "$d/test"
"$d/test"
clang++ "$@" -O3 -dynamiclib "$s/replay.cpp" -o "$d/compare.dylib"
