#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
temp=$(mktemp -d)
trap 'rm -f "$temp/gateway" "$temp"/*.h "$temp/lwip/sockets.h"; rmdir "$temp/lwip" "$temp"' EXIT
mkdir "$temp/lwip"
for name in esp_crt_bundle esp_transport_ssl esp_transport_ws esp_wifi lwip/sockets; do
    touch "$temp/$name.h"
done
# Exercise the exact TX method with queue and codec stubs.
sed -n '/^    void playback(){$/,/^    }$/p' firmware/main/duplex.inc > "$temp/playback.h"
c++ -std=c++17 -I"$temp" scripts/test_gateway.cpp -o "$temp/gateway"
"$temp/gateway"
node scripts/check_handoff.mjs "$temp/gateway"
