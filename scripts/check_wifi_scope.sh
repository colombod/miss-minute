#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
L=.private/lean-4.36.0-darwin_aarch64/bin/lean
for spec in ResponseScope TemporalEcho WifiScope PauseScope; do "$L" contracts/$spec.lean; done
python3 experiments/response-scope/verify.py
stage=${1:-.private/pause-wifi/pause-sim}
.private/paired-intent/run scripts/check_scoped.py "$stage"
clang++ -std=c++17 -I"$stage/main" scripts/test_pause.cpp -o "$stage/test_pause"
"$stage/test_pause"
.private/tools/bin/python scripts/test_scope_trace.py
sh scripts/check_gateway.sh
clang++ -std=c++17 scripts/test_duplex.cpp -o "$stage/duplex"
"$stage/duplex"
cd backend
node_modules/.bin/tsc --noEmit
node --test test/reply-scope.test.mjs test/duplex.test.mjs test/live.test.mjs test/ima.test.mjs test/call-loop.test.mjs
