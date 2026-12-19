# Echo consistency — rejected offline

One simultaneous comparison across 77 archived, dual-channel badge recordings (30,800 frames). The same frozen model fed both decision rules. No fitting, threshold sweep, device run or provider call. The [protocol](protocol.md) fixes the rule and groups. The [ledger](../../contracts/evidence/echo-consistency.json) records each eligible candidate as [frame end ms, R, B, W, S] with W and S in units of 1/65536.

| Paired recordings | Baseline pass | Candidate pass |
|---|---:|---:|
| Training regression | 12/12 | 10/12 |
| Corrected offline qualification | 12/12 | 10/12 |
| Duplex replay, through prior mute | 9/11 | 8/11 |

The other seven files comprise one synchronization pair, two superseded pairs with insufficient drive and one incomplete-run control. They were replayed and retained. The candidate had one false start among 39 speaker-only recordings. The old rule also had one, on a different take. Ten of the corrected offline pairs came from the original split. Two use the approved recaptures. These are development results on known recordings. Replaying a recording after the old output was muted cannot recreate uninterrupted sound or measure physical latency.

The candidate suppressed the 1440 ms false start on duplex 20 and accepted the previously missed duplex 21 utterance at 4780 ms, 64.625 ms after arrival. Pair 17 triggered before speech on both datasets and fired on the offline control. Pair 22 missed the second onset deadline in both. Duplex 19's first decision occurred 10 ms after the recorded mute, so it received no credit. Training pair 7 missed a start and 9 was late.

[Lean arithmetic](../../contracts/EchoConsistency.lean) covers the integer rule, monotonicity and overflow bounds under the stated input limits. It does not certify the physical predictor or floating-point FFT. The C++ tests include in-phase, inverted and quadrature waveforms. The [recorded counterexample](../../contracts/EchoWitness.lean) proves no single rational multiplier of this budget can both suppress the pair 17 control candidate and admit either timely candidate on pair 22's second onset. It says nothing about other detector architectures. Keep the existing baseline and reject this veto.

For a read-only audit from the repository root run `python3 experiments/echo-consistency/verify.py` (add `--private` on the acquisition Mac). Check both Lean files with Lean 4.36.0. The comparison entry point is locked against a second run.
