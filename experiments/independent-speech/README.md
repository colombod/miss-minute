# Independent speech evidence under uncertain echo prediction

**Reject the candidate.** On the speaker-only continuous playback session it vetoed both false cuts and all later opportunities. It also disqualified 71 of 78 intended interruptions. Keep the existing detector frozen. This evaluation made no hardware, network or model calls.

## What was measured

The [predeclared rule](protocol.md) asks whether residual spectral energy R exceeded a conservative estimate U of possible speaker-only error. The input B is the frozen predicted error budget summed over three frames. The 12 original fit controls set a monotone upper envelope. Only a strictly positive margin allows the existing guard to spend a response. Predicted error is an estimate, and the control recordings also contain room sounds. The classifier, front end, guard and weights were reused from the frozen diagnostic build.

The [ledger](../../contracts/evidence/independent-speech.json) contains 90 unique synchronized files, 37,003 frames. These are the 85 original tracks, four later response-scope device tracks and one 28.06 s speaker-only recording containing both passages. No raw synchronized pair exists for the original Wi-Fi false cut. Its telemetry cannot be replayed as microphone input. All input hashes and archived cut times matched. C++ and the separate Python decision calculation agreed on all candidate frames.

| Set | Baseline | Candidate |
|---|---:|---:|
| Unwanted votes on 44 clean control files | 2 | 0 |
| Fit regression events | 24/24 | 1/24 |
| Qualified offline events | 24/24 | 3/24 |
| Duplex events | 22/22 | 1/22 |
| Quiet events | 4/4 | 1/4 |
| Later device events | 4/4 | 1/4 |
| Competing-speech votes on four files, separate | 8 | 8 |

A pass requires the correct reply ID, a decision within 300 ms of onset and no later than any recorded mute. Thirty-seven events had no vote, seven were late and 27 fell after the recorded mute. Playback was already altered in those 27 cases, so those later votes cannot establish an active interruption. The sync and two superseded weak-drive mixtures were diagnostic only. They lost all six votes. These are retrospective decision timings. No physical speaker stop was measured.

## Why this failed

A transient in fit control 1 at 7.38–7.40 s contributed 1,219,523 of the maximum 1,220,431 residual energy over 60 ms. In one 10 ms bin microphone RMS rose from 57 to 957 while the electrical reference fell from 6 to 4. The cause of the sound is unknown. The frozen classifier did not mark it as speech. Treating every control residual as uncertainty from echo nevertheless made this one weak-drive event the error ceiling for all 78 initial genuine votes. Their median residual was only 10.3% of that ceiling. None failed because of missing calibration support.

The two continuous false votes had residual energies of 62,399 and 26,827. Suppressing them with this ceiling provides little evidence of selectivity. Across the two passages the guard produced 45 eligible windows after allowing rejected votes to continue. None cleared the envelope.

The [saved-window audit](../../contracts/evidence/independent-speech-diagnosis.json) establishes a structural limitation. The transient requires U(158) ≥ 1,220,431. In the 71 failed events, all 472 eligible opportunities before their deadlines have B ≥ 214 and R ≤ 1,214,166. Every nondecreasing U covering that transient must reject all of them under the same strict rule. Changing the grid resolution cannot fix this. The result is specific to the stated assumptions and the frozen guard opportunities.

[Lean model](../../contracts/IndependentSpeech.lean) checks empirical coverage, minimality, monotonicity, latch safety and conditional evidence beyond a norm bound. [Lean limitation](../../contracts/IndependentSpeechLimit.lean) proves the numerical exclusion given the audited premises. Python checks the recordings and the premises. Lean does not prove acoustic causality, future coverage or equivalence of deployed code.

## Decision

Separate speaker-linked error from microphone-only transients before constructing an uncertainty estimate. A useful next investigation would test whether residual peaks track the playback harmonics and timing across independent control passages. The same evidence must be checked on quiet speech over playback. Keep unrelated room noises as negative examples for speech detection. A new measurement of uncertainty alone cannot identify a specific speaker.

Run `sh experiments/independent-speech/verify.sh` from the repository root to verify the proofs and saved evidence without repeating inference. The original comparison is locked against a second run.
