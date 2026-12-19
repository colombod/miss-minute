#!/bin/sh
# Offline only. No credentials, hardware, cloud APIs, or installation.
set -eu
cd "$(dirname "$0")/.."
temp=$(mktemp -d)
trap 'rm -f "$temp/ima" "$temp/playout" "$temp/call_policy" "$temp/jitter" "$temp/capture" "$temp/duplex" "$temp/volume"; rmdir "$temp"' EXIT
for name in ima playout call_policy capture duplex; do
  c++ -std=c++17 "scripts/test_$name.cpp" -o "$temp/$name"
done
"$temp/playout"
"$temp/call_policy"
"$temp/capture"
"$temp/duplex"
if [ -f .private/live-one/reply.s16 ] && [ -f .private/gate-c-voice/ask2.pcm ] && [ -f .private/gate-c-voice/ask5.pcm ]; then
  c++ -std=c++17 -O2 scripts/test_volume.cpp -o "$temp/volume"
  "$temp/volume"
  node backend/test/live-count-replay.mjs
fi
sh scripts/check_gateway.sh
if [ -f .private/eve-audio/physical-064.pcm ]; then
  c++ -std=c++17 scripts/test_jitter.cpp -o "$temp/jitter"
  "$temp/jitter" <.private/eve-audio/physical-064.pcm
fi
if [ -f .private/eve-audio/physical-066.pcm ]; then
  node backend/test/rendered-count.mjs
fi
if [ -f .private/eve-audio/false-onset.pcm ]; then
  node backend/test/recorded-echo.mjs
fi
IMA_TEST="$temp/ima" sh contracts/check.sh
(cd backend && ./node_modules/.bin/tsc --noEmit)
if [ -f .private/eve-audio/badge-bench-count.pcm ] && [ -f .private/eve-audio/stop.pcm ]; then
  node backend/test/noisy-room.mjs
else
  echo "Acoustic replay unavailable without the local lab fixtures" >&2
  exit 1
fi
if [ "${HOST_ONLY:-0}" != 1 ]; then sh scripts/build.sh; fi
