# Offline echo cancellation decision · 16 December 2026

**Stopped at the desktop comparison. Keep ESP-SR.** One diagnostic capture and one paired comparison were run. No detector thresholds were changed. No new firmware candidate, paid session or deployment was authorized by this result.

The [existing architecture](duplex.md) already uses the badge's synchronized electrical reference and ESP-SR full-duplex cancellation. The early mute decision also uses microphone bands before the cleaned stream is available. The experiment asked whether replacing the front end could provide a cleaner early stream for detecting simultaneous speech.

The frozen minimum was 10 dB less speaker-only residual, at least 90% of baseline waveform similarity and 70.795% of projected speech amplitude on both clips, and at most 40 ms additional lag. All requirements had to pass before implementation. A one-use launch record and a separate comparison marker blocked repeat execution. The comparison process had a 240-second timeout and firmware restoration was independent of its exit status.

## One paired result

The 1.85B diagnostic image 8c95302b57da captured ten seconds of speaker playback, microphone mix and reference. The microphone and reference peaked at 14,049 and 1,694. After trimming the lead-in, both processors received the same 9.36 seconds of source data, first alone and then with two prerecorded questions added to the mic channel. The ordinary speech multiplier was 0.10. ESP-SR ran on the badge with normal suppression. SpeexDSP 1.2.1 ran on the Mac at 16 kHz with 20 ms frames, a 160 ms filter and its linked default preprocessor. The 24 kHz data was resampled to 16 kHz for the comparison. The first second and last half second were excluded from residual RMS. The room was uncontrolled. The metric includes background noise and any differences in suppression or gain.

| Measure | ESP-SR | SpeexDSP |
|---|---:|---:|
| Speaker-only output RMS | 12.00 | 766.41 |
| First clip similarity | 0.879 | 0.372 |
| Second clip similarity | 0.957 | 0.735 |
| First clip projection | 0.709 | 0.866 |
| Second clip projection | 0.876 | 0.877 |
| Matched lag on both clips | 92.46 ms | 20.00 ms |

The residual improvement was −36.11 dB, computed as 20 log10(12.00 / 766.41). Both similarity requirements failed. Matched waveform lag does not measure when the speaker stops. No end-to-end interruption latency, independent double-talk detector, hardware ceiling or general ranking of these libraries was established. The [aggregate evidence](../contracts/evidence/dsp-ab/bounded-comparison.json) contains no raw microphone audio.

Regular 0.7.13 (8ba10a773baa) passed readback with all other flash ranges unchanged. Boot 35903fa1 remained stable and reported NET 1 1 1, STATUS 1 1 0 and volume 80. The experiment is closed.
