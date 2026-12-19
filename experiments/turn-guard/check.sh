#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
d=.private/turn-guard
s=experiments/turn-guard
mkdir -p "$d"
clang++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined "$s/test.cpp" -o "$d/test"
"$d/test"
clang++ -std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Werror -dynamiclib -I.private/residual -Iexperiments/paired-intent -Ifirmware/main "$s/stream.cpp" -o "$d/stream.dylib"
