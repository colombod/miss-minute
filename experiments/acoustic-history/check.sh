#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
d=.private/acoustic-history
mkdir -p "$d"
for spec in AcousticHistory HarmonicTime HarmonicCollision TemporalEcho ResponseScope; do
  .private/lean-4.36.0-darwin_aarch64/bin/lean contracts/$spec.lean
done
python3 experiments/response-scope/verify.py
clang++ -std=c++17 -Wall -Wextra -Werror -O2 -ffp-contract=off -dynamiclib -I.private/flow-control/shadow/main experiments/acoustic-history/screen.cpp -o "$d/screen.dylib"
.private/tools/bin/python experiments/acoustic-history/evaluate.py
