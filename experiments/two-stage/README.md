# Two-stage interruption · qualification closed

> [Later overlap audit](../overlap-audit/README.md) found silence at both synthetic onsets. These timings do not establish interruption during audible playback.

**Failed offline. Hardware blocked.** One scored run on 16 December 2026. Start 19:23:59 UTC. Evaluation completed at 19:27:13 UTC, before the 20:53:59 deadline. No retries, firmware changes, device qualification, deployment or paid calls.

[Criteria](contract.md) · [Lean model](../../contracts/TwoStage.lean) · [Raw results and source hashes](../../contracts/evidence/two-stage.json) · [Signal processing](prepare.py) · [Session controller](loop.mjs) · [Scoring](score.mjs)

| Synthetic case | First pause / confirmation | Second pause / confirmation | Verdict |
|---|---|---|---|
| Near, mixed, room, fan and late echo with speech (5) | 220 / 400 ms | 60 / 260 ms | Pass |
| Clean asks without local speech votes (2) | 80 / 160 ms | — | Pass |
| Echo only, including room, fan and late echo (4) | None | None | Pass |
| Impact and ringing noise | Three pauses, zero cancellations | — | Fail |
| Unintended speech | 80 / 160 ms | — | Fail |

All 12 intended events retained contiguous decoded pre-roll covering injection. All 6825 simulated capture frames reached the classifier. The five double-interruption fixtures share the same two injected phrases. They test different acoustic conditions, not ten independent speakers. Two clean clips used a two-second silent prefix as in the early screen. The previous cold-start timings are not directly comparable.

## Why the candidate failed

The echo veto stopped the noise edge at 1520 ms. Three later edges opened holds at 2640, 6700 and 8780 ms. The classifier rejected all three by timeout, preserving playback order but costing 400 ms each. Preventing cancellation alone leaves 1.2 seconds of unwanted pauses in this ten-second clip.

The background clip was an ordinary spoken question labelled as unintended. Both detectors accepted it. The input contains no explicit signal identifying the intended speaker or addressee. This is a failure of the assumption that speech confirmation establishes intent. It does not show that the board cannot support interruption.

## Verification boundaries

Lean checked abstract capture, hold, expiry, fresh evidence, stale rejection, post-cut fencing and capacity under paced arrivals. Executable checks covered 481 sample boundaries, four injected confirmations and ordered resume. Recorded count reconstruction passed checkpoints 6, 32 and 50 and suppressed 51 at 99540 ms on the endpoint replay. The transcript and receipts were reconstructed. No conversational answers were generated or heard.

The timer measures virtual input onset to a pause at the host controller, excluding computation time, network and physical speaker drain. The opening 1.5 s assumes no near speech. The 64 ms path fit uses host linear algebra and is not qualified for ESP32 resource limits. The archived input does not react when simulated output stops. No new firmware is installed. No follow-on experiment is scheduled.
