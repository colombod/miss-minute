# Supplemental offline qualification and isolated target replay

**12/12 strict pairs passed, 24/24 valid interruptions under 300 ms.** Median 84.1 ms, maximum 223.7 ms. No speaker-only starts or excess mixture starts. [Original replay](../turn-guard/README.md) remains 10/12. The combined result retains its ten valid pairs and replaces only the two inadequate playback measurements with the [supplemental recordings](../../contracts/evidence/drive-recapture.json).

| Pair | Fresh onset delays, ms | Minimum drive ratios | Speaker-only starts |
| --- | --- | --- | --- |
| 19 | 100.8, 60.8 | 0.562, 0.573 | 0 |
| 21 | 115.0, 55.0 | 0.564, 0.541 | 0 |

The threshold for sustained drive is greater than 0.10 in every 60 ms bin. Both recordings in each pair passed transport, loss and clipping checks. The measured offsets between the two external clips agreed within one sample per pair. The speaker and external clips were reused. Their relative timing was selected once from the previous electrical playback reference. No detector feedback, repeats or parameter changes. See [protocol and recorder exception](protocol.md). The badge ran at 80 during capture and the Mac speakers at 88. This is a regression test with recorded human speech replayed in the room. It does not establish accuracy on unseen speakers, environments or volumes.

## Isolated ESP32-S3 test after qualification

The [target replay](../../contracts/evidence/drive-replay.json) streamed just the four fresh captures over USB into a temporary build, with the frozen model and guard. All 1,600 actions agreed with the host frame for frame, including veto and consumed states. Wall time around observe_frame was 11.84 ms median, 12.83 ms p99 and 12.854 ms maximum. Zero frames reached 20 ms. The processor yielded between groups of frames. This does not demonstrate scheduling alongside the full live audio stack. Response IDs still come from the speaker schedule. No physical cut, resume, live voice or network session was exercised. The offline onset numbers are frame timestamps, excluding compute and mute latency.

Run these from the project root for read-only evidence checks. On the acquisition Mac, append `--private` to the last two commands to check the private captures and restoration receipts.

```sh
python3 experiments/residual/verify.py
python3 experiments/turn-guard/verify.py
python3 experiments/drive-recapture/verify.py
python3 experiments/drive-recapture/audit_target.py
```

The first two commands verify the historical results. The latter two check the supplemental gate and target run. The experiment files and aggregate receipts contain no microphone waveform or Wi-Fi credentials. The backup, PCM files, lab builds and flash receipts remain private.
