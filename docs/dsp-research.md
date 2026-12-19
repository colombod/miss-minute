# Miss Minute · Hearing a quiet interruption over loud playback

16 December 2026 · Research and experimental design · No production changes

**First find out where the user’s voice disappears.** Compare the raw microphone mix, the echo-cancelled signal and the local mute vote on the same timeline. If the user is present at the microphones but disappears after echo cancellation, compare ESP-SR’s normal and aggressive suppression. If speech survives but is rejected by the detector, test frequency-dependent echo estimates. If local mute already happens promptly, investigate the server confirmation and playback drain separately.

The accepted edge case stays visible in reporting. At the quietest synthetic input, 116 of 606 combinations took over 300 ms, with a worst case of 860 ms. The host test forces voice activity on and synthesizes the processed microphone signal. It cannot evaluate ESP-SR suppression, actual VAD recall or real speaker stop time. The failed live call saved no raw microphone stream. Its cause remains unknown. See the [replay and limitations](first-live-test.md).

## What fits the badge

The [Waveshare 1.85B](https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.85B) has two microphones, two 240 MHz cores, 512 KB SRAM and 8 MB PSRAM. The [firmware](../firmware/main/duplex.inc) feeds a combined microphone and synchronized electrical reference to a 16 kHz full-duplex ESP-SR front end. It keeps the 24 kHz raw channels for local analysis. RX and TX ran on core 0 and the coordinator ran on core 1 in the [recorded call](../contracts/evidence/live-0.7.11/first.json).

The earlier image reported 44,075 bytes of free internal memory and 4,064,204 bytes of free PSRAM at one sampling point. Neither number guarantees contiguous allocation or minimum headroom. The reported 28.364 ms peak ends before FIFO extraction, correlation, FFT and mute decisions. Measure end-to-end processing, queue depth and both cores before adding work. At 240 MHz, 20 ms represents 4.8 million cycles per core shared with other tasks.

| Priority | Candidate | Reason to test | Principal risk |
|---|---|---|---|
| 1 | Same FD low-cost mode, normal vs aggressive nonlinear suppression | Existing setting, no second processing pipeline | More speaker leakage |
| 2 | Echo prediction and normalized coherence per frequency band | Reuses the existing complex transform and separates voice from leakage | Bad adaptation can learn the user as echo |
| 3 | Track the delay of the processed microphone stream | Detect whether delay escapes the current 80–112 ms window | Pitch harmonics create false delay peaks |
| 4 | FD high-performance mode with the same mic mix | Supported alternative if suppression alone fails | CPU bursts and cache contention |
| 5 | Noise tracking by band during changing conditions | Useful when VAD or continuous playback prevents room calibration | Absorbing soft speech into the background |

### 1 · Preserve voice before changing the detector

The installed ESP-SR headers expose `aec_nlp_level`. The current configuration leaves the field at the library default. [Espressif documents aggressive as the default](https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/acoustic_echo_cancellation/README.html) and describes normal as gentler on speech. Log the effective configuration and compare explicit `AEC_NLP_LEVEL_AGGR` and `AEC_NLP_LEVEL_NORMAL` with the same capture. Keep VAD, gain, room learning, buffering and thresholds fixed. Reject any gain in sensitivity accompanied by self-interruption. Do not infer this setting caused the previous miss.

[Espressif’s S3 AFE table](https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/benchmark/README.html) lists MR FD low/high feed CPU at 12.1/12.5% and fetch at 9.8/9.8% of one core. PSRAM rises by 36.1 KB. The benchmark includes WakeNet and uses different hardware. The separate AEC page’s timing table identifies a P4 test setup. Neither predicts badge scheduling. The [previous dual-channel trial](duplex.md) dropped 228 of 1,000 RX blocks after cache and scheduling changes. Keep both microphone channels available for diagnosis, defer full dual-channel processing.

### 2 · Estimate the speaker’s contribution in each band

A user may be quieter overall yet dominate several frequencies. The current [spectrum](../firmware/main/spectrum.hpp) already separates 17 low-frequency bands for onset decisions. Before discarding phase, accumulate smoothed microphone power, reference power and complex cross-power per bin. Compute magnitude-squared coherence from those averages. A single unsmoothed bin gives a meaningless value of one for nonzero signals. Aggregate across each band only after allowing for phase differences. See the [normalized correlation paper](https://ieeexplore.ieee.org/document/824701/) and WebRTC’s [subband detector](https://webrtc.googlesource.com/src/+/201168a998a4368ebc4349fc12485c2299f731f9/modules/audio_processing/aec3/subband_nearend_detector.cc).

Learn band leakage ratios only from confident speaker-only frames. Freeze on suspected user voice, clipping, mute and path changes. During pauses, decay the estimated reflection tail as in the [AEC3 residual estimator](https://webrtc.googlesource.com/src/+/526e228d25f83b1023760d3835f33d622c7b9f5f/modules/audio_processing/aec3/residual_echo_estimator.cc). Compare excess speech-band energy against **both** projected echo and room noise. Low coherence alone can also mean a knock or fan. Initially log hypothetical decisions without changing audio or mute behavior.

Four floats for 68 bins plus two floats for 17 bands cost about 1,224 bytes of state, excluding alignment and scratch space. No additional transform is required. [ESP-DSP benchmarks](https://docs.espressif.com/projects/esp-dsp/en/latest/esp32/esp-dsp-benchmarks.html) give 44,594 S3 cycles for an optimized 512-point complex FFT, about 0.19 ms at 240 MHz. That is a library kernel reference, not a measurement of the current hand-written transform.

### 3 · Keep time and background estimates honest

The [delayed residual scan](../firmware/main/duplex.hpp) can evaluate 129 × 400 products per active frame. Log the best lag, runner-up confidence and edge hits. If stable, a ±4-sample search needs 3,600 products versus 51,600 for a full scan. Reacquire on loss of confidence or buffer discontinuity. Never update lag from a suspected interruption. [AEC3’s matched filter](https://webrtc.googlesource.com/src/webrtc/+/f54860e9ef0b68e182a01edc994626d21961bc4b/modules/audio_processing/aec3/matched_filter.cc) is a useful reference.

Count time since the last valid room update. If speech gating, zero-filled output or continuous playback starves learning, test subband minima and speech-presence-weighted smoothing inspired by [Cohen’s IMCRA](https://numana.uni-koeln.de/sites/kunoth/user_upload/Mathematical_Foundations_Data_Analysis/SS19/Materials/IMCRA.pdf). Evaluate only on bands free of strong speaker energy. Keep an independent ceiling for residual echo.

## Decision experiment

1. Reuse identical, consented multichannel recordings for every variant. Feed pre-recorded samples into the actual ESP-SR library on the badge with codec output disabled. Existing selected-output files alone cannot supply those channels. Until recordings exist, synthetic fixtures can test scheduling and invariants.
2. Hold out voices, rooms and playback material. Include silence, speaker alone, user alone, simultaneous speech, gain changes, movement, fans and impacts. [Microsoft’s AEC Challenge](https://github.com/microsoft/AEC-Challenge) provides independent real and synthetic material. It cannot reproduce the badge’s exact electrical reference path.
3. Compare onset to local vote, electrical quiet, server cut and first preserved user syllable separately. Report p50, p95, misses and false reductions per speaker-hour. Track VAD recall, clipping, queue losses, high-water marks and CPU by stage. Measure echo attenuation on speaker-only intervals. During overlap measure preservation of the known user signal too.
4. Keep a candidate only if ordinary interruptions, speaker-only safety, two follow-ups and exact count resumption remain intact, with no added drops. Rank survivors by quiet-speech latency and intelligibility. No paid conversation is needed to choose the DSP candidate.
