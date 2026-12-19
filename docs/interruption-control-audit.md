# Why an interruption can disappear

16 December 2026. Source audit and deterministic host probes. No firmware or deployed service changes.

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
