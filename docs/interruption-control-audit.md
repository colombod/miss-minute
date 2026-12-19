# Why an interruption can disappear

16 December 2026. Source audit and deterministic host probes. No firmware or deployed service changes.

## What other implementations do

| Source | Relevant behavior | Applicability |
|---|---|---|
| [Waveshare factory TTS start](https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/blob/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/factory/components/AIChats/XiaozhiApp.cpp#L1218-L1241), [mode arguments](https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/blob/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/factory/components/AIChats/XiaozhiApp.cpp#L2057-L2076), [abort](https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/blob/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/factory/components/AIChats/XiaozhiApp.cpp#L1082-L1109) | Enables the wake-word detector, disables ordinary voice processing during a reply, and can abort on wake word. | Board and codec reference. This path does not demonstrate arbitrary speech interruption. |
| [Upstream Xiaozhi firmware](https://github.com/78/xiaozhi-esp32/blob/8b51b123bcbc4bd7877f5fcab326fb774bff4f78/main/application.cc#L1084-L1094) and [mode selection](https://github.com/78/xiaozhi-esp32/blob/8b51b123bcbc4bd7877f5fcab326fb774bff4f78/main/application.cc#L1306-L1308) | The realtime state keeps voice processing enabled during output when AEC is configured. | Continuous capture and speech processing during replies. |
| [Independent Xiaozhi server](https://github.com/xinnan-tech/xiaozhi-esp32-server/blob/90242ce4876eb2eceecff0345defd0060ca5a1f9/main/xiaozhi-server/core/handle/receiveAudioHandle.py#L16-L34) | Runs VAD on incoming audio, can abort under client AEC and continues to send frames to recognition. | Recognition and interruption have distinct roles. This is a separate open-source server, not proof of the commercial backend. |
| [LiveKit interruption recovery](https://docs.livekit.io/agents/logic/turns/tuning/) and [adaptive interruption handling](https://docs.livekit.io/agents/logic/turns/adaptive-interruption-handling/) | Handles rejected interruptions and can distinguish speech from intentional interruption. | Useful control pattern. Realtime model mode and ownership of turn detection matter. It does not repair loudspeaker echo. |
| [Espressif VADNet](https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/vadnet/README.html) and [WebRTC demo](https://github.com/espressif/esp-webrtc-solution/tree/main/solutions/openai_demo) | Preserving speech onset matters when VAD lags. The demo uses a different board by default and OpenAI Realtime. | Preserve captured frames once. No timing guarantee transfers to this board. |
| [OpenAI GPT-Live](https://developers.openai.com/api/docs/guides/live-conversations) and [evaluation harness](https://developers.openai.com/cookbook/examples/audio/voice_agent_evaluation) | Continuous media clock, application-managed playback and separate input/output events. | Keep the capture clock moving during a provisional hold. Distinguish sending silence from sending the user's speech. |

Pinned Waveshare, upstream application and independent server files were compared byte-for-byte to the linked commits. No vendor firmware was run.

## Reproductions

Run from the repository root with the existing backend dependencies and private synthesized fixtures.

```sh
c++ -std=c++17 scripts/diagnose_interruption.cpp -o /tmp/mm-interruption-probe
/tmp/mm-interruption-probe
node scripts/diagnose_interruption.mjs
.private/lean-4.36.0-darwin_aarch64/bin/lean -DwarningAsError=true contracts/ProvisionalPlayback.lean
```

[Device probe](../scripts/diagnose_interruption.cpp) exercises the actual Playout and WirelessHold types. It mirrors the codec drain and assumes synchronous scheduling, filled buffers, no subsequent local votes, no server cut and no hardware delay. One vote produced 60 held evidence ticks. The [gateway](../firmware/main/gateway.hpp) advanced through 63 selected frames during 1,260 ms of modeled mute including drain. The [TX worker](../firmware/main/duplex.inc) withholds credit for muted writes but does not restore the advanced cursor. This is a deterministic loss mechanism. It does not identify which historical calls encountered it.

[Backend probe](../scripts/diagnose_interruption.mjs) uses local Silero inference and the actual liveConversation handler with a fake WebSocket, 20 ms virtual ticks, synthetic continuous playback receipts, no matched echo, a clean prerecorded question and no device VAD. The first independent server speech decision was at 240 ms. Without the badge vote 172 frames to the fake upstream contained zero non-silent frames. With a local vote the handler opened a replacement at tick time 260 ms and passed speech into it. These are isolated replay results, not network or speaker latency.

With a single initial vote and speech delayed until 400 ms, repeatedly sending the held mute as evidence still caused replacement at 660 ms. Sending only the fresh vote did not. The latter case also loses receipts while muted, so the overlap window can expire. The change alone is insufficient. [SpeechGate](../backend/lib/vad.mjs) uses local agreement as a requirement during sustained overlap. The [gateway handler](../backend/lib/live.mjs) substitutes silence when the gate withholds audio. This explains how a functioning mic can appear deaf.

Allowing server VAD alone also failed. All four archived synthetic negative fixtures triggered at 540 ms without the echo veto. Applying the archived veto removed two, leaving false triggers on echo at 6,940 ms and noise at 1,820 ms. These are old synthetic fixture outputs. No failure rate for real rooms can be inferred.

## Bounded design decision

Separate the fresh acoustic observation, the speaker hold state, and the decision to retire a reply. Continue echo-cleaned capture with sequence numbers and pre-roll. Evaluate interruption independently of the hold bit. Keep the matched-echo veto. Preserve a safe unplayed boundary on suspicion. Rejecting the suspicion resumes that boundary. Only confirmation retires the old playback epoch. A server-only fallback still needs independent evidence against echo and a test for unintended audio forwarding. Do not remove the existing gate in production on these results.

The C++ alternative consumed all 100 frames in order with peak 75 pending and 63 additional ticks. That is a queue model, not an installed fix. [Lean](../contracts/ProvisionalPlayback.lean) checks capture progress, frozen cursor, exact resume, epoch change and capacity conditional on room. It assumes a known playback boundary. The 240-slot ring, 254-frame receipt age, already submitted DMA, maximum temporary delay and repeated holds need implementation-level handling.

The next decision can be made without acoustic tuning. One deterministic integration test must preserve every unplayed sample exactly once across a rejected hold, reject stale evidence, keep the microphone running, prevent replay after confirmation and avoid queue or receipt overflow under repeated holds. Separately require clean speech with a missed badge vote to reach the recognition path while all archived echo-only negatives stay silent. If either fails, stop before device qualification. The existing physical 300 ms requirement remains unproven. No restart of the previous DSP experiment is implied.
