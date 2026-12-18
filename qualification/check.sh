#!/bin/sh
# Local checks only. Requires Lean 4.36, Node 24+, backend packages and C++17.
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -f "$tmp/history" "$tmp/pause" "$tmp/duplex"; rmdir "$tmp"' EXIT
for spec in contracts/*.lean; do "${LEAN:-lean}" "$spec"; done
for test in history pause duplex; do
    "${CXX:-c++}" -std=c++17 -O2 -ffp-contract=off -Ifirmware/main "scripts/test_$test.cpp" -o "$tmp/$test"
    "$tmp/$test"
done
sh scripts/check_gateway.sh
git apply --check qualification/meter.patch
cd backend
node lib/build-client.mjs
node_modules/.bin/tsc --noEmit
node --test test/reply-scope.test.mjs test/duplex.test.mjs test/live.test.mjs test/ima.test.mjs test/call-loop.test.mjs
