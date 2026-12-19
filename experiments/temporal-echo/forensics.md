# Investigation of the four fresh badge captures

The [device result](../../contracts/evidence/temporal-device.json) remains failed. The controls contain substantial additional speech. A concurrent call is plausible, but these captures have no separate call channel and cannot identify the speaker or source. No transcription was performed.

The [decision windows](../../contracts/evidence/temporal-windows.json) compare 60 ms ending at each logged badge decision against the same time in the previous recording of that fixture. The speech score is the last complete 32 ms Silero frame ending by the decision, after subtracting the frozen electrical echo prediction. It is a model score, not a probability of call interference.

| Fixture | Decision times in ms | Speech scores | Earlier scores | Residual RMS relative to earlier |
|---|---|---|---|---|
| 20 control | 300, 3900 | .983, .990 | .000, .002 | 37.7×, 14.4× |
| 20 mixed | 280, 3900 | .971, .992 | .001, .019 | 11.2×, 6.6× |
| 21 control | 380, 3880 | .856, .988 | .000, .000 | 54.2×, 39.8× |
| 21 mixed | 860, 3920 | .981, .978 | .001, .011 | 174.5×, 64.9× |

All eight windows had at least three consecutive frozen classifier positives and squared spectral similarities between .0025 and .1487, below the ordinary cutoff of .5. The earlier recordings had zero consecutive positives at those times. The 3900 ms mixed decision on 20 had 115 consecutive positives, or 2.3 seconds of sustained classification across the response boundary. Reopening the latch for the new response permits ongoing speech to stop it again. A new onset is not required.

In two muted intervals per control (1–3.5 s and 4.4–7.3 s), the independent speech detector marked 5.344 s across 10.8 s against zero in the earlier controls. Electrical reference RMS was below one PCM unit in each interval. Mixed speech stimuli aligned to 1513 and 5113 ms on 20 and 1096 and 4696 ms on 21, all after the stops. Thus the captures cannot establish intentional interruption latency or clean-room self-interruption performance. They do show susceptibility to competing speech.

[Diagnostic replay](../../contracts/evidence/temporal-forensics.json) uses nominal playback IDs because exact per-frame TX IDs were not stored. Both detectors reproduced all eight early stops within 40 ms. A zero route in that file can mean the simulated response was already stopped. Use the independent logged-tick windows above for acoustic evidence. No claim is made about the exact firmware branch.

The scripts use the local neural-overlap environment. Run forensics.py then decision_windows.py only on a fresh output directory with the original private inputs and pinned library. Both preserve existing reports by refusing to overwrite them.
