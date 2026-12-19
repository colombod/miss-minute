#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
lean=${LEAN:-lean}
"$lean" -DwarningAsError=true contracts/Loop.lean
"$lean" -DwarningAsError=true contracts/Minute.lean
"$lean" -DwarningAsError=true contracts/Duplex.lean
"$lean" -DwarningAsError=true contracts/GateC.lean
"$lean" -DwarningAsError=true contracts/GateD.lean
test "$("$lean" --run contracts/Duplex.lean)" = "$(cat contracts/duplex-vectors.txt)"
actual=$("$lean" --run contracts/Minute.lean)
test "$actual" = "$(cat contracts/allow.txt)"
cd backend
npm test
