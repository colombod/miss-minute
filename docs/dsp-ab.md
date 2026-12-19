# ESP32-S3 offline suppression comparison

The experiment compares normal and aggressive nonlinear processing in ESP-SR full-duplex low-cost mode. Both passes run on the badge with the same two-channel PCM input and a newly initialized AFE. The app uses the production VAD, echo checks and local decision logic. It has no provider connection. The replay clock advances in real time, but the speaker and microphone are closed during replay.

## Result on 16 December 2026

**Neither mode passed speaker-only safety.** Retain the current production setting. The [paired measurements](../contracts/evidence/dsp-ab/separated.json) cover one synchronized capture, ten silent replays on the same boot, identical inputs within each pair, and reversed order on the quiet repeat. The lab image SHA-256 is `8c95302b57dab0fe23919c7281ad2c5a11d2c8a7c08a549f8c14d1ee1adefdb1`. Its default profile reported aggressive, filter length 4 and 96 ms minimum speech. The saved speaker volume was 80. The largest raw microphone sample magnitude was 14,570 and reference peak was 1,689. The speaker and microphone provided the echo path. Both interruptions were injected locally during replay, with no person speaking the test questions.

| Local reduction after clip start | Normal | Aggressive |
|---|---:|---:|
| Ordinary, first clip | 220 ms | 220 ms |
| Ordinary, second clip | 60 ms | 60 ms |
| Quiet, first clip | 460 ms | 1,260 ms |
| Quiet, second clip | 280 ms | 280 ms |

The quiet repeat reproduced the two values for each mode. The first quiet clip had VAD at 400 ms in normal and 980 ms in aggressive. Its loudest-overlap window had reference RMS 454.8 versus 224.7 on the second clip. The ordinary and quiet multipliers were 0.10 and 0.035. They are not calibrated human speech levels.

With the original lead-in, normal triggered on the speaker alone at 1,000 ms and aggressive at 1,020 ms. With 640 ms trimmed both stayed clear in the final run. The processed speaker-only RMS with that trim was 86.07 in normal versus 46.70 in aggressive. This suggests a tradeoff between retaining soft speech and leaking speaker audio. Different trimming also changes AFE frame alignment and startup history. No causal inference or live cut is established.

An initial unscaled fixture clipped and was rejected. A preliminary reduced-level capture triggered both modes at 960 ms but the first injection had very weak speaker overlap. Another exploratory run triggered both even after trimming. Its two injection windows overlapped each other and are excluded from the comparison. The final script enforces separation and minimum reference energy.

### Measured cost

Physical capture processed 500 frames. Coordinator service averaged 17.84 ms, with 30.52 ms p95 and 32.15 ms maximum. The old partial peak would have reported 26.91 ms. Of those 500 frames, 254 exceeded 20 ms of service. Feed and fetch including preparation averaged 16.88 ms, residual analysis 0.24 ms, FFT 0.60 ms and decision 0.09 ms. The queue absorbed bursts during this short sample. Across all eleven runs the RX and TX sampled depths never exceeded two, there were no reported queue losses or AFE gaps, and silent replay service averaged 17.73–17.96 ms per run. These figures exclude Wi-Fi and TLS. No conclusion about available production CPU headroom follows.

The coordinator stops after its final submission. One or two queued writes can be retired at teardown. Physical capture completed 499 TX iterations for 500 analyzed frames, with a trailing silence pad. The experiment measures decision timing and cannot certify electrical stop latency or speech heard at the speaker.

## Timing contract

The third value in `FDRUN` now reports peak coordinator service time in microseconds per **20 ms frame**. Earlier versions measured just one 10 ms input block through feed/fetch. The lab preserves that old maximum as the third field of `FDHEAP`. A historical value and a new value are not directly comparable.

| Field | Interval or meaning |
|---|---|
| wait | Both RX queue receives, including queue copy |
| feed | Work surrounding both reads, resampling, AFE feed and available fetches |
| residual | FIFO extraction, synchronous correlation, delayed reference and near speech selection |
| bridge | From processed microphone readiness to submission, including the USB fixture copy or call coordinator |
| fft | Spectrum transform and band measurement |
| decision | Room update, local vote, mute handling and TX queue submission |
| service | Feed through decision, excluding RX waits |
| elapsed | Wall time of the coordinator iteration including waits |
| rx / tx | Sampled queue occupancy including the just-received RX block and after TX submission |
| FDTX | Completed TX worker iterations and their longest wall time in microseconds. Fixture TX uses simulated pacing. |
| FDHEAP | Free internal and external memory minima sampled every 50 frames during the run, then the legacy peak |

These wall intervals include task preemption. They do not measure CPU utilization or include asynchronous AFE worker time as an extra sum. A service burst over 20 ms can be absorbed by buffered input. Check overruns, queue losses, FIFO underruns and completed samples together. Electrical quiet and audible end-to-end delay need separate measurements. Stage arrays are sent after the test with CRC and verified for both timing identities on every frame. Summaries are p50, p95, p99 and maximum in that order. The regular image omits the capture command and stage arrays.

## Reproduction

Build with `sh scripts/build_dsp_ab.sh` using the cached ESP-IDF image. The special build skips network initialization. Use the existing identity-bound backup and app-only installer, preserve the current verified image for rollback, and verify protected ranges and boot state afterwards. Never ship this USB research image as a regular update.

With that image on the badge, run `.private/tools/bin/python scripts/dsp_ab.py .private/comparison.json` for the synthetic baseline. Adding `--sound` plays one ten-second count fixture scaled to 35% amplitude at the saved volume. The badge captures the average of both microphones and its electrical reference synchronously at 24 kHz. Replay duplicates that mix into the microphone slots. Averaging before resampling can differ slightly from production rounding. Capture disables local attenuation to keep the stimulus intact. A tap can stop capture. No audio is sent to a cloud service. The report retains hashes and numeric results only. The physical run requires the private count and question fixtures.

The speaker-only controls measure false local reductions with the original lead-in and after trimming to two frames before strong electrical activity. The replay treats all frames as selected and does not reconstruct the network playout mask. The other cases add two known speech waveforms to the microphone channel alone. A minimum 1.5 s gap separates the end of one clip and the next injection. The quiet condition is repeated in reverse mode order. Identical SHA-256 values per pair verify the PCM. The first rising local reduction within 1.5 s of each injected clip is measured from clip start. Inspect the complete list for off-window or held events. VAD timing is the first positive frame relative to the injection window and can include hangover. Projection is matched amplitude, similarity is normalized correlation over the best lag within 240 ms. Neither is intelligibility. The fixture never performs a server cut, so these results cannot establish conversation quality or paid model behavior.
