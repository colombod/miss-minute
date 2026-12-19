#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
d=.private/independent-speech
mkdir -p "$d"
s=.private/flow-control/shadow/main
for spec in IndependentSpeech TemporalEcho ResponseScope; do
  .private/lean-4.36.0-darwin_aarch64/bin/lean contracts/$spec.lean
done
python3 experiments/response-scope/verify.py
clang++ -std=c++17 -Wall -Wextra -Werror -O2 -ffp-contract=off -DGUARD_TARGET -dynamiclib -I"$s" -I"$s/paired-intent" experiments/independent-speech/replay.cpp -o "$d/probe.dylib"
.private/tools/bin/python experiments/independent-speech/evaluate.py
