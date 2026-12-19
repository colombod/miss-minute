# Miss Minute · offline interruption decision

**Reject the detector for deployment. Retain the output controller as a reference.** One frozen run on 16 December 2026, started at 18:25:14 UTC, score completed at 18:29 UTC. No second candidate. No device, service or paid model test.

## Output control

[Controller](../experiments/interrupt-control/controller.mjs) and [host checks](../experiments/interrupt-control/control.test.mjs) use a synchronous sink with an exact accepted sample count. Each of the 481 possible boundaries inside a 480-sample frame recovered in order after rejection. A confirmed cut invalidated queued output. Duplicate, stale and expired decisions could not cut the new reply. Capture advanced during holds. The first test harness omitted the second write at boundary 480. That setup was corrected before the locked evaluation.

[Lean](../contracts/InterruptControl.lean) checks abstract transitions and conditional bounds. It assumes accurate acceptance counts and paced arrivals. It does not verify the JavaScript implementation, I²S drain, physical audibility or scheduling.

| Hold length | Requested | Accepted | Refused | Peak of 240 slots | Samples delivered in order |
|---|---:|---:|---:|---:|---:|
| 200 ms | 4 | 4 | 0 | 53 | 389760 |
| 1260 ms | 4 | 3 | 1 | 202 | 389760 |
| 200 ms | 25 | 22 | 3 | 233 | 2405760 |

Refusal preserves queued output but would miss a real interruption. The backlog persists until a gap or cut. Faster bursts can still terminate the reference controller. No claim of unlimited pauses or compatibility with existing badge receipts.

## Recognition

[Contract](../experiments/interrupt-control/contract.md) · [fixture hashes](../experiments/interrupt-control/fixtures.json) · [one scoring run](../contracts/evidence/control-once.json) · [scoring source](../experiments/interrupt-control/score.mjs)

Four of thirteen fixtures passed. Timings are fixture milliseconds, excluding network, speaker drain and wall-clock inference. The table uses the first event after each injection from the raw pauses and cuts arrays. The frozen scorer pairs by ordinal position, so its negative second delays reflect extra events during the first utterance. Those are failures, never negative physical latency. No rescoring.

| Case | First pause / cut | Follow-up pause / cut | Extra events |
|---|---:|---:|---|
| Near | 220 / 400 | 200 / 260 | 1 pause |
| Mixed | 340 / 400 | 200 / 260 | 1 pause |
| Room | 340 / 400 | 200 / 260 | 1 pause |
| Fan | 340 / 400 | 140 / 200 | 1 pause |
| Late echo with speech | 340 / 400 | 200 / 260 | 1 pause and cut |
| Two clean clips without local votes | 360 / 420 each | — | none |
| Four echo-only clips | none | — | none |
| Impact and ringing noise | — | — | 4 pauses and 1 paired cut |
| Background voice with simulated local speech | — | — | 2 pauses |

The injected stop clip starts with nonzero samples. Its first 20 ms RMS is 220 in the original PCM before scaling. The processed near-only recording first becomes nonzero 44 ms after injection. In all four mixed cases the first clear remote edge is at +340 ms and the first non-vetoed local edge at +400 ms. Neither can drive a sub-300 ms pause with this policy. The paired false cut at 1800 ms in the noise fixture also rules out blaming the remote fallback alone.

The 2139 ms stop utterance outlasts the 1100 ms rearm interval. The harness keeps treating audio as interruptible after a cut without waiting for actual new playback. Its extra tickets expose a missing playback eligibility check, not proof of a second audible interruption. Future integration must bind tickets to actual rendering and end-of-utterance state. That change alone cannot repair late first evidence or the paired noise cut.

The next useful evidence would be synchronized pre-suppression microphone, render reference and residual audio on the same clock to determine where early speech is lost and whether an earlier independent cue survives noise. These archived outputs do not establish a hardware limit. No follow-on run scheduled.
