# Staged GPT Live measurement

Run from the private workspace. Copy this directory into ignored private staging beside the historical live-qualified and live-history captures. Never commit the working copy, credentials, binaries or raw recordings. The relay candidate has payload SHA-256 42f9ed8c363a3f311c13af80f70f0ead67328687df6f6415508eb6d56d33b7f4. The normal firmware to restore is b95be51134ab70d568966fab726da70654dcf713f65eb88b2b09bf1fcc3c2152.

The staged firmware starts from the metered build of the normal app. Use configure.py with the verified immutable deployment host, build using ESP-IDF 5.5.4 with MINUTE_RESPONSE_SCOPE=1 and CONFIG_WS_BUFFER_SIZE=4096. The staging.invalid parameter is for compile checks only. Never flash the placeholder build. The metered app sends staging credentials only to the pinned TLS host. It accepts a temporary authorization header over local USB and requires a successful check-only WebSocket handshake before the one-shot command. Tokens stay out of firmware and NVS.

Build player.swift with swiftc as player. The offline.py check uses archived electrical envelopes without opening the audio device. The two questions each require five consecutive driven 20 ms frames without a mute or a cut. Quiet restarts the window. The separate scorer checks continuity through measured microphone onset. A word ending naturally before mute remains unverified. Only a measured transition with a strict upper bound under 300 ms passes. Confirm actual answers and count order from the speaker capture separately. A natural run without a false vote cannot demonstrate automatic recovery by itself.

The launcher requires a separate private staging wrapper to verify deployment, authorization, firmware and backup hashes, save settings, arm the badge once and restore in a finally block. The production alias must stay unchanged. A failed gate does not authorize another paid run.

## Synthetic-only test build for December 19

This mutually exclusive alternative to the older meter patch is for the bench only. The badge evaluates acoustic interruptions locally. It transmits only a fixed sequence of synthesized samples, silence, control bits and playback receipts. It exposes a microphone availability bit and codec speaker reference over USB. No measured microphone waveform leaves the device. Prompt triggers cannot establish acoustic onset, so the historical latency scorer does not apply. This check cannot prove the normal microphone path.

Run the following offline checks from the repository root on macOS with Daniel and Samantha installed, Python 3, NumPy, FFmpeg, C++17 and the backend dependencies. Use a fresh private directory. Synthesizer or FFmpeg differences may produce a different hash, which stops the test. Do not substitute recordings.

```sh
umask 077
mkdir -p .private
python3 scripts/gate_c_sources.py .private/gate-c-voice
python3 -B qualification/staged/check_fixture.py
python3 -B qualification/staged/check_synthetic.py .private/gate-c-voice
node backend/test/hosted-dialogue.mjs --check .private/gate-c-voice
```

Only in a disposable copy, run the following to build the fixture. The image omits normal touch and inbox handling. Keep it separate from all installation packages.

```sh
git apply qualification/staged/synthetic.patch
cp qualification/staged/synthetic.hpp firmware/main/
python3 -B qualification/staged/synthetic.py .private/gate-c-voice firmware/main/prompts.hpp
sh scripts/build.sh
```

The private wrapper prepares a pinned host and temporary grant, verifies the paired and unpaired check-only handshakes, matches the device and two complete backup reads, records a reservation, and verifies a rollback dry run before touching flash. It builds the player, preloads all five prompts, and runs a private copy of synthetic_call.py with --once only on the synthetic image. Use the existing identity-bound installer with both previous and target image receipts. On exit restore and verify the prior image, protected regions, volume and mute, revoke temporary access and recheck both aliases. A stage failure ends the run. The scripts contain no deployment access, pairing credentials or flash authorization.

The separate hosted-dialogue.mjs --once test uses only generated input with simulated votes and receipts. Its positional arguments are the fixture directory, a private directory containing host.private and auth.private, the path to the isolated test token, and a new private output directory. It requires the same reservation, access and revocation discipline. The report records 20 ms frames and millisecond offsets. Check the returned audio for answers and count order separately.
