#!/bin/sh
set -eu
cd "$(dirname "$0")/../firmware"
umask 077
mkdir -p build-gate-d
# Private, time-limited test credential. Never read the production key.
node -e 'const t=require("fs").readFileSync("../.private/gate-d/device","utf8");if(!/^mma1\.miss-minute\.[a-f0-9]{32}\.[a-zA-Z0-9_-]{86}$/.test(t))process.exit(1);console.log("#define GATE_D_TOKEN "+JSON.stringify(t))' >build-gate-d/identity.h
docker run --rm -e MINUTE_GATE_D=1 -v "$PWD:$PWD" -w "$PWD" "${MINUTE_IDF_IMAGE:-espressif/idf:v5.5.4}" idf.py -B build-gate-d build
