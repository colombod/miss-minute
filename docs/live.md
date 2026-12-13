# Live USB conversations on firmware 0.2.0

Hold until **Live** appears, then release and speak. The badge continues listening between replies and during playback. Say a correction over the current answer. You can also tap during playback to cut the answer, then speak. Tap while listening to close the microphone. The relay ends an idle session after 30 seconds. The firmware limits a session to three minutes.

When idle, swipe to adjust volume. The speaker and microphones are close together. If the speaker masks your interruption, tap once while it speaks. If you see **Hold to talk** instead of **Hold for live**, the device is in the earlier one-turn mode.

## Run on a paired Mac

Use the [paired environment](prototype.md#pairing-and-local-tools), Python 3.11 or newer with compatible LiveKit wheels, Node 24 or newer and the same verified badge. Install the updated dependencies.

```sh
.private/tools/bin/python -m pip install -r scripts/requirements.txt
(cd live && npm ci --ignore-scripts)
.private/tools/bin/python scripts/live.py --check
./scripts/start.sh
```

The optional link check opens the speaker with silent output and the microphone disabled. It should exchange 250 frames in about five seconds. Stop any previous relay before opening USB. The relay arms live mode on connection. A physical hold starts each session. If the badge resets, restart the relay. The Mac must be awake and connected. Without the live relay, standalone Wi-Fi uses [one turn per hold](prototype.md). Run the [Wrath worker](constellation.md) separately for agent delivery.

## What runs where

* The badge clocks 20 ms frames, each with 480 mono samples, over USB. Sequence and CRC checks stop a damaged stream. A lost link stops the audio session. Audio capture starts after the physical press. No wake word is active.
* The Mac runs LiveKit’s WebRTC echo canceller, high-pass filter and noise suppression at 10 ms intervals. It uses the speaker signal as its echo reference. During playback the host passes the echo-filtered microphone frames straight to the live session. It keeps the filter open briefly between syllables. When a voice-like frame survives echo cancellation, playback ramps to 12 percent of the original amplitude over 10 ms. The volume recovers gradually after a pause. This leaves the saved volume unchanged. The Realtime service detects an interruption. Tapping during playback still cuts the reply immediately. A limited in-memory buffer preserves speech while connecting.
* Vercel authenticates the paired workspace, issues a short-lived Realtime client secret and restores up to eight completed text exchanges from the past 24 hours of activity. The long-lived API key stays server-side. The USB relay reads the Mac’s private badge credential. Keep it paired to the same workspace as the badge.
* The SDK connects directly to OpenAI Realtime over a single WebSocket per live conversation. It streams microphone audio as it arrives, waits for end-of-speech and transcription for command routing, then starts playing the response as audio arrives. Voice activity or a tap requests interruption and drops queued audio. The WebSocket transport estimates how much audio has played. The codec can still have a few frames buffered.
* Only confirmed messages go through the Wrath mailbox. The agent has its own persistent Constellation session. Interrupting playback cannot retract a sent message. Miss Minute uses the Realtime session plus Vercel context. It has no separate Constellation instance.
* The live client saves completed text exchanges asynchronously after the audio queue drains. Interrupted answers are excluded from the saved turn pairs. A networking error can lose a checkpoint. Audio frames are processed in memory. Keep the synthetic test credential separate from the real badge.

## Verification

Ask for a slow count, interrupt with “Stop, just say pineapple”, then ask “What fruit did I ask for?” Verify that the count stops, the answer changes, and the next question retains context. Also let an answer play without speaking to check for feedback. The synthetic USB test demonstrated the interruption and follow-up with the ADC disabled. The user then confirmed a spoken interruption on the badge with WebRTC echo cancellation. An additional local speech classifier blocked quiet corrections during playback and was removed. If the room is noisy, check both false interruptions and missed first words. In a follow-up test, a synthesized correction mixed with reflections of the actual streamed reply stopped the count and the assistant recalled the corrected word. Physical results still depend on the room. Very quiet speech can be suppressed during loud playback, and increased sensitivity may admit background voices. The tests use optional private, synthesized PCM fixtures for overlap and steering. No actual user audio is needed.

The legacy API now reports the failing stage in a response header. For a storage precondition failure, the server fetches authoritative metadata, rechecks the full stored snapshot and retries only the conditional storage write. It never submits the speech or handoff twice as part of this recovery.
