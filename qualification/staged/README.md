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

## Speaker-only notification recovery

This separate test uses the isolated Gate D service and two prerecorded clips. It requires the device binding, protected backups, a verified prior image, the original private Gate D workspace and unexpired test credentials. It never uses the production pairing as a test bearer. Verify the service identity and source. Run `.private/tools/bin/python -B qualification/staged/inbox_call.py --check` from the paired checkout to verify the empty queue, authentication rejection and both fixture digests before touching hardware. The test service must have no model credentials. Never issue these test jobs to an ordinary inbox.

Extract a fresh source archive to a separate private folder. From the original source root run `python3 -B qualification/staged/inbox_fixture.py "$DISPOSABLE"`, then run `sh scripts/build.sh` inside the copy. The script refuses changed sources and working trees. The disposable build uses the same inbox controller and codec writes. It disables touch and the voice command loop, accepts only the Gate D endpoint and arms once per boot with a temporary USB credential. The first playback uses the existing diagnostic interrupt after four blocks. The volume override is RAM-only.

Follow the identity, backup, rollback and app-only readback checks above. Only on that verified temporary image, run `.private/tools/bin/python -B qualification/staged/inbox_call.py --once "$PRIVATE_RUN"` from the paired checkout with a new owner-only evidence directory. Keep the driver in a restoration wrapper. It records job IDs privately before enqueue, checks duplicate rejection, confirms the first clip remains pending after interruption, enters the ROM download path, queues a second clip while the app cannot poll, checks out-of-order rejection, then reboots and rearms. It checks codec completion lengths, ordered server closure and an empty authenticated read. Never acknowledge unplayed audio to clear a failed test. On exit restore and read back the prior app and all protected data, check the volume and perform a silent connectivity check. A missing write receipt requires recovery inspection first.

This isolates reboot and reconnection from the separate paid speech rendering checks. Codec completion does not prove what a listener heard. The deliberate pause does not test speech interruption.

## Bounded acoustic test

The separate mic_fixture.py diagnostic uses the same stage and boot checks as the fixed-input test. In a separate fresh export, run `python3 -B qualification/staged/mic_fixture.py "$DISPOSABLE" "$DEPLOYMENT_LABEL"` from the original source tree and build the copy. Verify that the deployment label belongs to the protected gateway before installation. This fixture sends **real badge microphone audio** to the named gateway and OpenAI. It requires authorization for the physical audio test. The on-device classifier continues running during playback. USB reports only the microphone availability bit, diagnostic counters and speaker reference.

The host first confirms that physical playback of the next computer-generated prompt has started, then sends its single trigger. The ordered triggers 1, 2, 4, 5 and 6 admit 131, 115, 110, 114 and 102 frames at most. Each window is bounded by both elapsed time and frame count, including 320 ms of front-end allowance. Outside these windows the gateway receives silence. Maximum acoustic transmission is 11.44 seconds. Room sounds concurrent with prompts can be included. A separate, identity-bound private launcher must perform preflight, serialize admission with gateway_trial.py, restore app and volumes, reconcile usage, revoke access and verify both aliases. A diagnostic pass cannot establish ordinary continuous upstream behavior or an untethered installation.

## Audit the speaker recording

Install the Python dependencies from scripts/requirements.txt. Set RECORD to the microphone JSON path from the release report. Run the following from the extracted source tree with the WAV in its parent directory and the corresponding record in results.

```sh
python3 -B qualification/staged/verify_reference.py \
  "$RECORD" ../speaker-reference.wav
```

Choose the record named in the release report. The SHA-256 digest covers PCM without the WAV header. The verifier checks the recording length, continuity counters, prompts, cuts and 50 independently located numbers. It groups samples above the review floor and reports the regions outside the expected speech bank. Listen to the recording, including the quiet sections immediately before each resumed number. This method cannot determine arbitrary answer content or acoustic latency. For example, the second run produced all 50 expected numbers but an unwanted 80 ms prefix appeared between the first answer and the next complete number. That run failed review.
