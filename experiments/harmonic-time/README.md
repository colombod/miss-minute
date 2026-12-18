# Harmonic and temporal evidence on the badge

**Reject the screen.** The added evidence distinguished some echo from incoming speech. It did not support reliable three-way identification. The classifier, existing guard, device and relay remain unchanged.

## One locked offline comparison

The [protocol](protocol.md) was fixed before scoring. The [ledger](../../contracts/evidence/harmonic-time.json) covers all 90 distinct synchronized recordings and 37,003 frames. Input hashes, frozen baseline cuts and available frame-by-frame decisions were checked. C++ and the independent Python decision logic agreed on every candidate frame given the same measured features. No fitting, variant selection, hardware or paid calls.

The screen compares the frozen FIR prediction with the microphone in three consecutive 20 ms frames. It measures periodicity using the strongest residual autocorrelation lag and the speaker reference at that lag. It also checks for residual energy concentrated in one frame. It can veto a candidate while allowing a later vote on the same reply. Only the original classifier and guard can initiate a vote.

| Recording group | Frozen | Screen |
|---|---:|---:|
| Unwanted votes on 44 non-competing control files | 2 | 0 |
| Fit regression events | 24/24 | 21/24 |
| Qualified offline events | 24/24 | 19/24 |
| Duplex events | 22/22 | 12/22 |
| Quiet events | 4/4 | 4/4 |
| Later badge events | 4/4 | 4/4 |
| All qualified events | 78/78 | 60/78 |
| Complete qualified pairs | 39/39 | 26/39 |
| Competing speech votes on four files | 8 | 8 |

A decision had to belong to the correct reply, be less than 300 ms from labeled onset and occur by the recorded mute. Seven were late, one was missing and ten came after playback had already been muted. Those ten cannot establish what would have happened had playback continued. Three additional diagnostic mixtures were replayed but excluded from the timing gate as before. No physical stop time was measured.

## What the evidence separates

- **Playback tracking.** The predictor accounted for over 75% of mic energy in at least two of three frames on all 45 guard opportunities across the two continuous passages. That same condition held for 39 of 78 first genuine interruption votes. Strong echo and genuine speech can coexist. Tracking alone blocked both original false cuts and cost 17 of the 18 failed events at their first opportunity.
- **Shared periodicity.** The residual and speaker reference shared a strong period in 29 of 45 continuous playback opportunities and 8 of 78 first genuine votes. At the two original false cuts the residual correlations were 0.250 and 0.520, versus reference correlations of 0.542 and 0.947 at the same lags. Only the second had shared periodicity. The harmonic branch uniquely vetoed one genuine first vote and no additional continuous-playback opportunities. These overlapping windows from one control session are correlated observations.
- **Room sounds.** Only one of the three preidentified microphone transients had the specified short, nonperiodic signature. At 7,420 ms in fit control 1, a single frame held 99.6% of residual energy. The other two remained unresolved. The source of those sounds is unknown. The archive has no independently labeled environmental noise class. These counts do not estimate general noise recognition accuracy. Competing speech remained indistinguishable from deliberate speech by this test.

## Why recombining these five flags cannot pass

The [audit](verify.py) found seven genuine events whose 23 total timely, pre-mute opportunities all had five-bit patterns also present during false speaker-only opportunities. [Lean](../../contracts/HarmonicCollision.lean) verifies that any deterministic rule using only this instantaneous mask that rejects every such echo pattern must miss those seven events. Its upper limit here is 71/78. This does not rule out continuous features, longer history or other methods. [The decision proof](../../contracts/HarmonicTime.lean) also checks latch behavior, veto eligibility, tracking implications and how harmonic agreement affects the rule. Lean assumes the measured inputs. It does not prove acoustic ground truth or numerical FFT accuracy.

For a new investigation, preserve the continuous measurements and compare changes across time around those seven collisions. Before claiming three-way performance, obtain independently labeled room-noise examples. No further comparison was run.

To verify the saved results without repeating inference, run `python3 experiments/harmonic-time/verify.py` and check both Lean files with the local Lean 4.36 toolchain. The original evaluation is protected by a one-run lock.
