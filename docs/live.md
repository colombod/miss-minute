# Wi-Fi Live conversations

See [voice detection and interruption](voice-interruption.md), the [current conversation loop](handoff.md) and the [release results](delivery.md). Hold the face until the listening bars appear, release and speak. Tap during playback to interrupt or while listening to close the mic. The scoped relay uses a 60-second inactivity policy and the device call limit is three minutes. The supervised test has a separate 40-second capture limit.

## Wi-Fi Live in 0.7.13

The paired ESP32-S3 authenticates a TLS WebSocket to `/api/voice`. It batches three compressed 20 ms frames, sends interruption votes separately from playback receipts and performs echo cancellation locally. A confirmed interruption can replace the upstream Live session while keeping the badge connection. [Follow the decision](voice-interruption.md#3-decide-whether-to-replace-the-answer).

### Silent replacement recovery

A replacement socket can return a transcript and only silent audio. After sealing the turn and waiting one second for audible output, the gateway may ask Realtime Mini for one short spoken answer to a standalone question. The input is only the latest recognized text, at most 256 characters. There is no microphone retransmission, tool, profile or history in that request. Action and personal intents are ineligible. A late answer must still own the same turn and reply, and audible primary output wins until commit. A cut, new turn or disconnect invalidates the response. Ineligible or unsuccessful recovery retains the repeat notice. The 6.5 second request deadline and 160 output tokens bound work. The same Live reservation covers up to two such requests and up to twelve Live connections. An incomplete usage record retains the full reservation.

## Extended diagnostics

The [serial control loop](../firmware/main/main.cpp) handles `PSTATUS`, `PNET`, `PINBOX` and the silent, paired `PCHECK` test. Timing controls `PTIMING` and `PTIMINGCALL` arm measurement of the next deliberately activated call. A real voice call can incur charges. Use the [release procedure](installation.md) for ordinary operation.

## Optional metered USB voice

Use the paired host described in [setup](prototype.md). Install the locked client and check the link before starting.

```sh
npm ci --prefix live --ignore-scripts
.private/tools/bin/python scripts/live.py --check
sh scripts/start.sh
```

The check uses silent loopback with the microphone off. A physical hold starts a USB voice stream. The Mac authenticates a single WebSocket to the fixed gateway using the paired token. It sends full 961-byte frames and uses a 16-frame lead. The gateway applies echo cancellation and meters the Live connection. A tap discards queued and in-flight audio up to that sequence. Responses missing their slot play as silence. A malformed packet, disconnect or backlog of 90 frames ends the stream. There is no automatic paid retry. A cold handshake exceeding 1.75 seconds can require a new hold. The scoped Wi-Fi path owns hands-free suppression and the [paced reader](paced-counting.md).

The USB helper no longer requests a direct client secret. The older SDK flow below is historical and its client-secret endpoint now rejects requests. The current USB helper has simulated transport coverage. No physical USB voice result is claimed.

## Historical firmware 0.5.2

The following wire format, limits and USB instructions describe the earlier implementation.


Hold until cream bars appear below the mouth, then release and speak. The badge continues listening between replies and during playback. Say a correction over the current answer. You can also tap during playback to cut the answer, then speak. Tap while listening to close the microphone. The relay ends an idle session after 30 seconds. The firmware limits a session to three minutes.

When idle, swipe to adjust volume. The speaker and microphones are close together. If the speaker masks your interruption, tap once while it speaks. The top settings row switches between **WI-FI LIVE** and **PUSH TO TALK**. Use **Debug** to inspect Wi-Fi, clock synchronization, firmware, pairing and the latest link status.

### Standalone Wi-Fi

After [phone setup](prototype.md), the badge opens a TLS-verified WebSocket to the configured Vercel host at `/api/voice`. It never needs a local gateway address. The server verifies the signed workspace before upgrading. Each 20 ms binary message contains one control byte and 480 little-endian 16-bit mono samples at 24 kHz. Ten frames can be in flight, giving the link 200 ms of headroom. Latency beyond that can stall playback. The Vercel function runs the LiveKit WebRTC audio processor and the same OpenAI Agents SDK conversation code as USB. The badge discards pending playback on a tap. It keeps temporary audio in RAM, with no persistent local transcript.

The active model conversation lives in OpenAI Realtime. On reconnect, private Vercel Blob supplies the last eight completed exchanges for the token's workspace, unless idle for 24 hours. An interruption before the playout queue drains drops that reply from the checkpoint. The server estimates playout from frame credits. The badge cannot attest that sound came out. Voice history, the single Wrath mailbox and the persistent Wrath ACP session are independent. Changing Wi-Fi leaves all three intact.

USB diagnostics `PSTATUS` show pairing, association and QR step without credentials. `PNET` reports configuration, clock readiness and live selection. `PCHECK` sends 100 silent frames on the authenticated socket with no microphone, agent or conversation writes.

### Optional USB mode on a paired Mac

Use the [paired environment](prototype.md#pairing-and-local-tools), Python 3.11 or newer with compatible LiveKit wheels, Node 24 or newer and the same verified badge. Install the updated dependencies.

```sh
.private/tools/bin/python -m pip install -r scripts/requirements.txt
(cd live && npm ci --ignore-scripts)
.private/tools/bin/python scripts/live.py --check
./scripts/start.sh
```

The optional link check opens the speaker with silent output and the microphone disabled. It should exchange 250 frames in about five seconds. Stop any previous relay before opening USB. The relay arms live mode on connection. A physical hold starts each session. If the badge resets, restart the relay. The Mac must be awake and connected. Standalone Wi-Fi has its own live path. The [Wrath worker](constellation.md) runs separately on the agent server.

### USB processing

* The badge clocks 20 ms frames, each with 480 mono samples, over USB. Sequence and CRC checks stop a damaged stream. A lost link stops the audio session. Audio capture starts after the physical press. No wake word is active.
* The Mac runs LiveKit’s WebRTC echo canceller, high-pass filter and noise suppression at 10 ms intervals. It uses the speaker signal as its echo reference. During playback the host passes the echo-filtered microphone frames straight to the live session. It keeps the filter open briefly between syllables. When a voice-like frame survives echo cancellation, playback ramps to 12 percent of the original amplitude over 10 ms. The volume recovers gradually after a pause. This leaves the saved volume unchanged. The Realtime service detects an interruption. Tapping during playback still cuts the reply immediately. A limited in-memory buffer preserves speech while connecting.
* Vercel authenticates the paired workspace, issues a short-lived Realtime client secret and restores up to eight completed text exchanges from the past 24 hours of activity. The long-lived API key stays server-side. The USB relay reads the Mac’s private badge credential. Keep it paired to the same workspace as the badge.
* The SDK connects directly to OpenAI Realtime over a single WebSocket per live conversation. It streams microphone audio as it arrives, waits for end-of-speech and transcription for command routing, then starts playing the response as audio arrives. Voice activity or a tap requests interruption and drops queued audio. The WebSocket transport estimates how much audio has played. The codec can still have a few frames buffered.
* Only confirmed messages go through the Wrath mailbox. The agent has its own persistent Constellation session. Interrupting playback cannot retract a sent message. Miss Minute uses the Realtime session plus Vercel context. It has no separate Constellation instance.
* The live client saves completed text exchanges asynchronously after the audio queue drains. Interrupted answers are excluded from the saved turn pairs. A networking error can lose a checkpoint. Audio frames are processed in memory. Keep the synthetic test credential separate from the real badge.

### Verification

Ask for a slow count, interrupt with “Stop, just say pineapple”, then ask “What fruit did I ask for?” Verify that the count stops, the answer changes, and the next question retains context. Also let an answer play without speaking to check for feedback. The synthetic USB test demonstrated the interruption and follow-up with the ADC disabled. The user then confirmed a spoken interruption on the badge with WebRTC echo cancellation. An additional local speech classifier blocked quiet corrections during playback and was removed. If the room is noisy, check both false interruptions and missed first words. In a follow-up test, a synthesized correction mixed with reflections of the actual streamed reply stopped the count and the assistant recalled the corrected word. Physical results still depend on the room. Very quiet speech can be suppressed during loud playback, and increased sensitivity may admit background voices. The tests use optional private, synthesized PCM fixtures for overlap and steering. No actual user audio is needed.

The legacy API now reports the failing stage in a response header. For a storage precondition failure, the server fetches authoritative metadata, rechecks the full stored snapshot and retries only the conditional storage write. It never submits the speech or handoff twice as part of this recovery.
