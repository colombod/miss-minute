# Early speech evidence · one offline screen

> [Later overlap audit](../overlap-audit/README.md) found silence at both synthetic onsets. These timings do not establish interruption during audible playback.

[Results](../../contracts/evidence/early-evidence.json) and [implementation](evaluate.py). This uses the original synthetic microphone mixtures and reference generator from scripts/duplex_lab.py. The inputs are reconstructed, not physical recordings. The archived lane uses stored front-end output. The three extra voice clips have no archived lane and start after two seconds of silence. The negative voice is ordinary speech labelled as unintended.

The host estimates a fixed linear echo path from the opening 1.5 seconds, assuming no user speech during calibration. Both lanes use the same causal periodicity and dynamic energy detector. Score the first edge per utterance strictly below 300 ms, penalize every other edge. Each edge represents a potential pause. No speaker, model confirmation or session switching was exercised. The estimator is an offline reference, with no claim of embedded compute feasibility.

| Matched case | Linear residual first / second (ms) | Archived first / second (ms) | Extra edges linear / archived |
|---|---|---|---|
| Near | 220 / 40 | 310 / 130 | 0 / 0 |
| Standard mix | 220 / 40 | 300 / 140 | 0 / 1 |
| Room | 220 / 40 | 310 / 130 | 1 / 1 |
| Fan | missed / 450 | 30 / 190 | 0 / 0 |
| Late echo | 220 / 40 | 310 / 140 | 1 / 1 |
| Echo only, four variants | — | — | 6 / 1 |
| Noise | — | — | 7 / 4 |

The archived fan edge at 2030 ms also occurred in the echo-only fan control. Its apparent 30 ms response cannot be credited to speech. Multiple linear false edges occur exactly at calibration exit. Other false triggers remain later. On the extra voice clips the linear detector fired at 80 and 70 ms on intended speech and 80 ms on unintended speech.

**Decision** Reject standalone early pausing. Earlier evidence exists under some conditions. A direct switch would increase false pauses. The different pipelines include buffering and filtering, so this does not isolate a particular suppression stage. The previous controller's 340 ms used a different detector. Compare timing within this table. No retuning or repeat run.
