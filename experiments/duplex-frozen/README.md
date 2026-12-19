# Physical duplex interruption — gate failed

The USB-only build integrates the frozen GRU and playback guard into the actual [duplex path](../../firmware/main/duplex.inc). The [worker](../../firmware/main/frozen_duplex.inc) receives the same raw microphone average and electrical reference as the recorder. RX and TX preempt inference on core 0. Core 1 runs the voice coordinator and feeds ESP-SR. TX issues the codec mute and feeds zeros until the next response. The lab uses the two recorded playback segments for response IDs. No network, backend cancellation, model session or production deployment was involved.

[Measurement protocol](protocol.md) · [Scheduling repair](recovery.md) · [Hardware data](../../contracts/evidence/duplex-frozen.json) · [Independent replay](../../contracts/evidence/duplex-frozen-audit.json)

Two incomplete host reads during startup preceded the first completed control. An empty USB line hid a watchdog warning. The unmodified scalar detector dropped 37 of 400 frames in control 13. That run was stopped and pair 13 was never repeated. The one execution change shared FIR loads across four outputs without reordering per-output sums. All features and decisions were identical on 9,600 archived frames on the Mac. The two builds and their hashes are retained separately in the private evidence.

The remaining 11 pairs ran once each. No detector, RX, TX or AFE frames were lost across 8,800 detector frames. Mean detector wall time was 10.67 ms, with 351 frames at or above 20 ms and a worst case of 196.33 ms. The queue absorbed bursts in this run. No hard scheduling guarantee follows.

| Pair | First stop bound (ms) | Second stop bound (ms) | Outcome |
|---|---:|---:|---|
| 13 | — | — | Incomplete control, no speech trial |
| 14 | 153 | 103 | Pass |
| 15 | 158 | 168 | Pass |
| 16 | 118 | 138 | Pass |
| 17 | — | 171 | First microphone comparison inconclusive |
| 18 | 89 | — | Second microphone comparison inconclusive |
| 19 | 116 | 136 | Pass |
| 20 | — | — | Speaker-only trigger at 1,440 ms, codec mute at 1,460 ms |
| 21 | 175 | — | Second interruption missed despite sustained playback |
| 22 | 178 | 178 | Pass |
| 23 | 176 | 176 | Pass |
| 24 | 133 | 93 | Pass |

Seven complete pairs passed. Of 22 attempted speech interruptions, 17 met the strict measurement rule, with median 152.7 ms and maximum 178.3 ms. These are conservative electrical transition bounds from measured speech arrival with a matched microphone cross-check. They do not measure independent sound pressure at the listener. The other five events remain uncredited. The archived alignment differs from local microphone and reference alignment by two samples on 17 and three on 18 in the failed windows. No retrospective realignment or credit was applied.

The frozen Mac implementation matched the ESP32-S3 cut frame indices for all 22 completed tracks on the revised build, including the false start and miss. Both problems reproduce from the recorded inputs. This rules out hardware-only decision divergence on those tracks. No causal claim about noise versus echo follows from a single control. Speaker-only controls exclude deliberate external speech but cannot exclude ambient sound.

The regular badge app excludes the experimental path. Run `python3 experiments/duplex-frozen/verify.py` from the repository root to verify the ledger, or add `--private` on the acquisition Mac for raw-file hashes and the restoration receipts.
