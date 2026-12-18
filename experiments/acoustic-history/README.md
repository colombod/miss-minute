# Miss Minute interruption history

The candidate prevented both known speaker-only cuts, including later opportunities on the same passages. It remains an offline candidate. [Seven timelines](../../contracts/AcousticHistory.html) · [Decision evidence](../../contracts/evidence/acoustic-history.json) · [Matched samples](../../contracts/evidence/acoustic-trajectories.json)

The frozen guard continues to propose interruptions. The [single test](protocol.md) keeps the harmonic screen and allows an echo-like proposal through when residual energy, relative to the predicted error budget, jumps above its recent range in two of three frames. The 300 ms history excludes those three frames. No matched recording, future frame or speech label enters the rule.

| Recorded outcome | Frozen | Harmonic screen | With history |
|---|---:|---:|---:|
| Unwanted votes on 44 controls | 2 | 0 | 0 |
| Genuine events within gate | 78/78 | 60/78 | 73/78 |
| Complete pairs | 39/39 | 26/39 | 34/39 |
| Competing speech votes | 8 | 8 | 8 |

None of the 45 opportunities in the two continuous passages escaped the veto. Two had insufficient history, including the first vote on passage two. All 45 came from one session. These data cannot guarantee freedom from self-interruption in new rooms, at different volumes or with other voices.

## Seven collisions

Values below are medians of normalized residual energy. The first column spans the 300 ms before onset, the second the three frames ending at the first baseline decision. The control column uses the same decision time in the paired speaker-only recording. The last column is the actual result within the 300 ms and recorded-mute limits.

| Recording and event | Before | At vote | Control | Threshold | Result |
|---|---:|---:|---:|---:|---|
| Badge 7, first | 0.52 | 0.11 | 0.05 | 1.27 | Miss |
| Badge 9, second | 0.17 | 0.38 | 0.14 | 1.00 | Late |
| Badge 14, second | 0.14 | 5.37 | 0.61 | 1.00 | Pass |
| Badge 22, second | 0.23 | 0.40 | 0.29 | 1.10 | Late |
| Duplex 14, first | 0.25 | 7.32 | 0.54 | 1.00 | Pass |
| Duplex 14, second | 0.20 | 28.35 | 1.08 | 1.00 | Pass |
| Duplex 22, second | 0.29 | 1.30 | 0.30 | 1.45 | After mute |

The three recovered events showed clear rises above their own baselines. Duplex 22 rose substantially against the matched control, but did not exceed the causal threshold before the recorded mute. The fifth failure outside these seven was duplex 17 first, 10 ms after the recorded mute. Neither post-mute vote can predict behavior under continued playback.

## Verification

The [Lean model](../../contracts/AcousticHistory.lean) checks integer threshold arithmetic, the bounded history, single-spike exclusion and latch invariants. It does not establish acoustic accuracy. The frozen detector matched the archived baseline across 90 files. C++ and Python agreed on novelty and decisions over 37,003 frames given the same front-end data and harmonic flags. The comparison is retrospective. No hardware, latency, CPU or paid tests were performed. The C++ screen consumes precomputed flags. Firmware integration is still needed.

The one-run evaluator reused a variable name, so it omitted the optional matched plots from its ledger. The separate trajectories script derives all 23 opportunities directly from the archived spectral features, using the previous seven-event certificate. It checks the resulting ratios and thresholds against the saved decision rows. Matched reference offsets were 0–6 samples, all within the same 20 ms frame.

To verify without running inference, run the local Lean compiler on the proof, then run `.private/tools/bin/python experiments/acoustic-history/trajectories.py` and `python3 experiments/acoustic-history/report.py` from the repository root. The original comparison is locked.
