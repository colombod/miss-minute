# Does the user actually interrupt audible speech?

[Paired measurements](../../contracts/evidence/overlap-audit.json) · [Validity rules](contract.md) · [Live reference recheck](../../contracts/evidence/reference-stop-audit.json)

**The old timings cannot establish double-talk performance.** The 2,000 ms injection had zero reference energy across all six 60 ms windows. At 6,400 ms both the preceding and the following 60 ms windows were silent. An output epoch was active, but no speech was playing at either onset.

The audit used the sealed observer executable with no parameter changes. It selected test sites using only speaker energy and checked that every paired background was identical outside the injection. The first count excerpt failed the preflight before running the observer. The accepted ten-second count excerpt starts at 2.2 s. The sweep sites were 2,620 and 6,540 ms, and the count sites were 2,080 and 6,400 ms relative to their excerpts.

| Source | Windows with an early edge | Also fired on control | Distinct windows |
|---|---:|---:|---:|
| Sweep | 8 | 3 | 5 |
| Spoken count | 8 | 7 | 1 |

A control response anywhere in the same 300 ms window makes the positive ambiguous, even if the two times differ. Only six of sixteen windows showed a response without a matching control. The controls produced 22 raw edges over the eight complete tracks. This diagnostic is upstream of the ESP-SR veto and remote classifier. An edge is not a cut. Near voice energy relative to the background ranged from −17.78 to −10.48 dB. This is a challenging synthetic mix, not calibrated human volume.

## Existing physical evidence

The old script started looking for silence **at** the mute command. The archived reference was already low for at least 10 ms in 0.7.12 and 140 and 170 ms in 0.7.13. The reported 367, 385 and 184 ms values time the command. None establishes a causal speaker stop. The original reports and raw observation times have been retained.

The [reference verifier](../../scripts/stop_evidence.py) requires active drive at the microphone-aligned onset and immediately before the action, ten complete low bins, and no rebound before the cut. For a strict 300 ms check it uses the end of the first low bin. Legacy summaries alone are insufficient. Even an electrical transition is not an acoustic microphone measurement. Future physical evidence needs independent continuous playback or a controlled baseline, a verified source and the actual speaker envelope.

Run the fixture preflight tests with `.private/tools/bin/python experiments/overlap-audit/test_overlap.py`. The [archived meter audit](../../scripts/audit_reference_stop.py) only reads local telemetry. The paired observer diagnostic is intentionally single use.
