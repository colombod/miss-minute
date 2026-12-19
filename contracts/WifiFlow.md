# Continuous speech Wi-Fi trial

**Failed on 18 December 2026. Neither intended stop latency is measurable.** One physical run used the same firmware image as [the active playback trial](WifiActive.md) on the ESP32-S3 badge at volume 80. The isolated [Vercel simulator](https://vercel.com/wintermute-team/miss-minute-gate-d/EwyWMz6KrYoATRXwMgzHriYJyxRj) added a flow mode using two fixed nine-second passages from its existing speech fixture. The simulation has no paid provider. The detector, thresholds, weights and speaker-stop rule were unchanged.

[Run evidence](evidence/wifi-flow.json) · [Decision frames around actual mutes](evidence/wifi-flow-votes.json)

The local simulated exchange recognized five inputs and handled two scripted cancellations. The 24 kHz fixture contains speech frames with quiet gaps removed. After limiting and IMA coding, the planned windows had minimum 10 ms RMS amplitudes of 151.6 and 207.9 in PCM units. The intended interruptions were about 6.6 s into each nine-second passage. These are preparation measurements only.

| Badge clock | Observation |
|---|---|
| 7,600 ms | First nonzero playback owner in the captured trace |
| 7,940–7,980 ms | Three consecutive positive scores of 0.976, 0.994 and 0.995. The echo check accepted the ordinary speech route with similarity 32,499 / 65,536. |
| 8,000 ms | First unprompted mute, before any corrective prompt was launched |
| 29,040 ms | First correction launched against sequence 1,375 of the second passage, after missing 617 |
| 29,240 ms | Second mute. The vote used a frame ending 160 ms after the late launch. Actual arrival of the late prompt is unknown. |
| 44,700 ms | Second correction launched against the follow-up answer at sequence 2,206, after missing 1,691 |
| 45,080 ms | Third mute, outside the intended exercise |

The trace establishes an unprompted first cut. It cannot distinguish speaker echo from room sound. The collector retained derived telemetry rather than raw microphone recordings. The two nominal correction windows in the run evidence are invalid for latency because neither contained its scheduled prompt. Three relay cuts matched three local mutes. No frame loss, clipping or reconnect occurred. Voice stack headroom was 14,320 bytes.

The original host scheduler accepted any sequence at or beyond a marker. After this run the flow scheduler was restricted to the exact marker. The [offline regression](../scripts/test_flow_schedule.py) verifies both skipped and present markers. This protects future measurements from late launches. It cannot resolve the unexpected first cut. No second hardware run was performed.
