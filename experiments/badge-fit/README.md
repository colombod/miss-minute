# Miss Minute · physical badge recordings, 17 December 2026

**Offline qualification failed. Three of eight held-out pairs passed.** The trained weights remain an experiment. The badge ran its USB capture application for data collection. The frozen detector ran on the Mac against the badge's recorded samples. Its C++ implementation also cross-compiled for ESP32-S3. No model was deployed.

[Recording protocol](protocol.md) · [Capture manifest](../../contracts/evidence/badge-captures.json) · [Training record](../../contracts/evidence/badge-fit.json) · [Held-out results](../../contracts/evidence/badge-validation.json) · [Frozen weights](badge-gru.npz)

## What the badge heard

The badge played speech through its own speaker. In each overlap trial the MacBook Pro speakers played two separate recordings of real people at the same time. The badge recorded its microphone average and electrical speaker reference together at 24 kHz. This tests real acoustic overlap in this room. It does not measure a specific live person's speaking volume. The badge kept volume 80. The source material came from the [Microsoft AEC Challenge](https://github.com/microsoft/AEC-Challenge/tree/8f861f0f8ffca26a3d1d16f17f2594ea89abe7ac/datasets/test_set_icassp2022). Recording IDs are distinct. They cannot establish unique human identities.

One synchronization pair, 16 training pairs and eight held-out pairs produced 50 eight-second recordings, totaling 400 seconds. Each pair used the same speaker stimulus with and without the external human speech. All 50 passed the USB checksum, source, frame, clipping and loss checks. One initial instrumentation failure was corrected using the original synchronization capture, with no repeat. The electrical reference permitted sample alignment of the two speaker recordings. The aligned speaker-only microphone was subtracted solely for finding the ground-truth near speech arrival. Neither the classifier nor training features received the difference signal. See the [instrumentation correction](protocol.md).

## Results

Each row represents one speaker-only control and one separate acoustic mixture. Times are milliseconds from measured speech arrival to the end of the C++ detector's decision frame. The speaker continued playing during capture. A physical stop and full conversation handoff were not tested.

| Pair | First decision | Second decision | Control starts | Verdict |
| --- | ---: | ---: | ---: | --- |
| 17 | 104 | 164 | 1 | Failed, speaker-only trigger |
| 18 | 354 | 414 | 0 | Failed, late |
| 19 | — | — | 0 | Failed, insufficient playback |
| 20 | 277 | 157 | 0 | Passed |
| 21 | — | — | 0 | Failed, insufficient playback |
| 22 | 313 | 1,444 | 0 | Failed, late |
| 23 | 264 | 164 | 0 | Passed |
| 24 | 114 | 94 | 0 | Passed |

Eight of 12 verified events had a decision before 300 ms. The median was 214 ms and the slowest was 1,444 ms. Pair 17 produced an event in the control 1,740 ms after capture started, about 224 ms after the corresponding first speech onset in the mixture. Excluding that contaminated session leaves six fast events in clean pairs. Pairs 19 and 21 failed the continuous electrical drive requirement and remain in the denominator. The uncredited raw decisions are preserved in the ledger. The sample is small, from one setting and geometry. No before-and-after performance claim can be made from different corpora.

## Engineering record

The existing [detector](../paired-intent/detector.hpp) received one full-batch adaptation of its 21,073 parameters, using all 12,800 training frames. The original weights, thresholds, three-window criterion and rearm settings are unchanged in the previous experiment. The new weights were sealed after 48 fixed epochs without using validation feedback. C++ and PyTorch produced identical decisions on 6,400 synthetic verification frames, with maximum score difference below 0.000001. The Xtensa object used 85,168 bytes of text and read-only data, and 208 bytes of persistent state beyond the existing spectrum. Device inference timing is unmeasured.

Run `python3 experiments/badge-fit/verify.py` from the project root to verify the evidence without running the model. On the original Mac, `--private` also checks the raw files and app restoration receipts. The private directory contains microphone recordings and the verified backup contains device settings. Keep both out of version control. The acquisition, fit and validation entry points are guarded against re-use. There were no paid inference calls or cloud deployments.
