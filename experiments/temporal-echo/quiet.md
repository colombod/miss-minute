# Quiet repeat on badge 11101

One physical run of the same four eight-second tracks with the sealed temporal firmware at badge volume 80 and Mac speaker volume 88. No changes to the classifier, thresholds, fixtures or scoring. The [capture ledger](../../contracts/evidence/temporal-quiet.json) retains hashes, quality checks and timings. All 1,600 detector frames processed with zero drops. Neither speaker-only control cut or muted.

| Fixture and event | Decision delay | Mute command delay | Electrical stop upper bound | Outcome |
|---|---:|---:|---:|---|
| 20 first | 298.5 ms | 308.5 ms | 328.5 ms | Late, also weak control drive |
| 20 second | 98.4 ms | 128.4 ms | unavailable | Output already quiet at onset |
| 21 first | 87.7 ms | 117.7 ms | 137.7 ms | Pass |
| 21 second | none | none | none | Missed with active output |

Times are relative to measured speech onset using the badge ADC clock. The upper bound ends the first quiet 10 ms output bin with sustained attenuation and a matched microphone check. A mute command alone earns no credit. Fixture 20 had an external source offset of about 262 ms from schedule, which shifted the overlap relative to playback. Control drive ratios of 0.083 and 0.099 both fell below the unchanged 0.10 requirement.

A separate read-only replay on the four fresh tracks with nominal response IDs reproduced every logged cut time. In the first 300 ms of the second interruption on 21, the longest run above the frozen classifier threshold was one frame. Three are required before the echo check. No candidate reached that check in the first second. On 20 first, the first qualifying candidate was accepted immediately at 2060 ms, leaving under 2 ms for the output to stop. Neither delay is explained by an extra veto from the temporal echo check in replay.

Only one of four attempts met all criteria. No conclusion about conversational reliability or immunity to competing talk follows from two clean controls.
