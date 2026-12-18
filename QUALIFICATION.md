# Miss Minute · December 18, 2026

This branch reconstructs the qualification milestones after the fact. The commit dates reflect recovery. The base is 634151f. The working directory used for deployment had uncommitted changes.

## Device and relay

The release sources under firmware/main include the actual staged classifier, FIR, temporal guard and history code. The build wrapper enables MINUTE_RESPONSE_SCOPE=1. Use ESP-IDF 5.5.4. The dependency template uses portable component paths. The original signed-in hardware environment, local credentials, build caches, private recordings and raw flash images are excluded. This is a source checkpoint, not a byte-for-byte flash backup. Do not use the generated whole-device flash command on a paired badge.

The backend production files match the source payload of deployment dpl_CW73DqAjcx3Xfzu58rF4Ry9ZL9rE. The deployment payload includes api and lib except tunnel_test.go and generated eve-client.mjs, plus root JSON and Go module files. Build-client generates the Eve bundle during installation. The deployment payload SHA-256 is df509227a04596cd6411717280b20c30940cba35d4a5d7fc7ceba0000f31c987.

## Offline and simulation

[Qualification record](contracts/WifiHistory.md) · [Simulator pass](contracts/evidence/wifi-timed.json) · [Offline parity](contracts/evidence/history-integration.json)

The fixed-clock Wi-Fi test passed with two continuous passages. The detector matched 37,003 frame decisions from 90 recordings. This did not establish the performance of paced live speech. The historical staging and replay scripts require the original private workspace. For review without that workspace, run the Lean files directly and compile scripts/test_history.cpp with C++17 and -Ifirmware/main.

## Production qualification failed

[GPT Live report](contracts/WifiLiveHistory.md) · [Measured failure](contracts/evidence/wifi-live-history.json)

The December 18 deployment answered both questions and resumed at 6 and 12. It cut off at 24 without a prompt. The second local mute took 1,122 ms. The production firmware SHA-256 is f998395cee9a6f003bfde7cb8c93d32ef35c6ce16b6eb637fb08f1dcee69880b. This version is **not qualified** for the hands-free interruption requirement.

The diagnostic delta from the release is in qualification/meter.patch. The original host script is preserved as qualification/live_call.py. The script depends on a privately provisioned badge and audio fixtures. The --once argument makes a paid call. Diagnostic capture preserved the speaker reference, but discarded raw mic audio, so the final interruption cannot be attributed conclusively.

## Repeatable local checks

With Lean 4.36, Node 24 or 26 and a C++17 compiler installed, run `npm ci --prefix backend` then `sh qualification/check.sh` from the repository root. Set LEAN to an absolute executable path if needed. This runs the eight proofs, host C++ checks, diagnostic patch check, TypeScript checks and 45 local relay tests. It requires no badge or API key. It does not replay the private recordings, build the ESP32 image or initiate a call.
