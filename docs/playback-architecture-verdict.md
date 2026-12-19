# Playback architecture review · 16 December 2026

**Rejected for implementation.** This was one offline review of the [proposed control path](interruption-control-audit.md). No acoustic tuning, product code edits, device access or model API calls. The [run log](../contracts/evidence/playback-review.txt) records executable counterexamples. Exit zero denotes successful execution of the probes, not product acceptance.

## Evidence

- **Speech evidence is missing.** With playback active, no echo veto and no local mute, the actual SpeakerTail encoder emits 8 for both VAD on and VAD off. The server cannot recover the local speech flag from this field. Raw audio remains available to the backend classifier. Holding a mute also repeats evidence, so the control protocol must separate a fresh observation from an ongoing action.
- **The two recognition policies fail different cases.** The [recognition probe](../scripts/validate_playback_architecture.mjs) used local Silero, 20 ms frames, three-frame IMA batches, current gain and recorded veto bits. With the local vote absent, paired recognition passed no clean speech. Removing the vote requirement passed 89 nonzero clean frames but also 53 nonzero noise frames. The four echo controls stayed silent. These are isolated gate outputs on synthetic fixtures, not a network call. The unpaired clean onset was observed at 320 ms of virtual audio, before network or speaker delay. The earlier uncompressed single-frame test had different timing. This does not establish a physical latency.
- **A pause consumes finite storage.** The [host probe](../scripts/validate_playback_architecture.cpp) uses Playout, WirelessHold and a mirror of the gateway capacity check. Twelve initial frames, one voiced arrival per tick, no spare rendering rate, and four false holds spaced four seconds apart reach 240 pending frames during the fourth hold at 12.78 s. This is a counterexample to a universal guarantee. The production implementation currently advances through muted frames. The overflow concerns the proposed frozen cursor. The actual wire and receipt tracker handle age 254, and 255 means stop. Increasing the queue alone is insufficient.
- **A receipt cannot locate a partial write.** The worker submits two halves. Zero and 240 full-level samples can both produce no receipt. Submitted audio is not necessarily heard. A verified boundary or a finer-grained output contract is required before claiming exact recovery.
- **Formal scope.** [Original Lean model](../contracts/ProvisionalPlayback.lean) and [adversarial lemmas](../contracts/PlaybackAdversaries.lean) checked. Capture continues in the model. Exact resume assumes a known boundary. Epoch and suspicion IDs can reject stale decisions when checked together. The queue conservation and missing-receipt counterexamples show why the existing assumptions are insufficient. Lean does not prove detector accuracy or hardware timing.

## Proposed next authorization · one 45-minute offline cap

One start timestamp, a fixed expiry, one candidate, one scored run, no automatic continuation after restart. All stages draw from the same clock. Do not start a later stage on failure.

| Elapsed | Deliverable | Stop condition |
|---|---|---|
| 0–10 min | Freeze a control contract and an independent fixture manifest. Separate raw local VAD, echo veto, mute state and a fresh event ID. Define expiry, safe resume boundary, capacity policy and what happens when there is no room. | Stop if independent cases, a reliable boundary or a bounded policy cannot be specified. Refusing a pause counts as a missed interruption if the user spoke. |
| 10–30 min | Build one host-only reference controller. Check capture continuity, unique ordered recovery after rejection, no old output after confirmation, stale decisions, partial writes and repeated holds. | Stop on a proof gap, duplicate, missing frame, unbounded latency, receipt ambiguity or overflow. No discarding speech to pass. |
| 30–40 min | Run one frozen evaluation with the wire codec and real classifier. Include speech without a mute, echo, noise and competing speech. | Stop on missing speech onset, any false acceptance or any decision path that has already spent the 300 ms speaker-stop budget. Passing this is still insufficient for hardware acceptance. |
| 40–45 min | Record the decision, limitations and evidence. Close the run. | No retuning, extra test cycle, hardware, cloud, or paid call. |

A separate hardware decision is possible only after all offline requirements pass. The original physical criteria remain in force. No further work is scheduled.
