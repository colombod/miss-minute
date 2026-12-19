#!/bin/sh
# Frozen model only. No corpus, training or hardware.
set -eu
cd "$(dirname "$0")/../.."
d=.private/paired-intent
s=experiments/paired-intent
mkdir -p "$d"
py=${FIT_PYTHON:-$d/run}
"$py" "$s/export.py"
for source in features portable frame; do
    dest=$source
    if [ "$source" = frame ]; then dest=local; fi
    if [ -f "$d/once.jsonl" ] && [ -f "$d/$dest.dylib" ]; then continue; fi
    clang++ -I firmware/main -I "$d" -std=c++17 -Wall -Wextra -Werror -O3 -dynamiclib "$s/$source.cpp" -o "$d/$dest.dylib"
done
"$py" "$s/test_adc.py"
