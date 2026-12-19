# Speaker-only investigation of the early interruption

On 18 December 2026 a single USB-only session on the badge reproduced **two false interruption votes in two passages**. No corrective speech was played. The original [Wi-Fi incident](WifiFlow.md) had decision telemetry but no raw recording, so this establishes a repeatable failure mode without proving what else was audible during that earlier run.

## Capture

The diagnostic build used the prior staged classifier, weights, residual predictor and temporal guard byte for byte. It used the same two nine-second 24 kHz mono inputs after speaker limiting and IMA decoding, volume 80 in RAM, a 7.56 s lead-in, 2 s between passages and a 500 ms tail. The second passage started earlier than in the failed conversation. No Wi-Fi, Vercel, model service or Mac prompts were involved. The classifier continued running while its mute latch was disconnected. One accepted vote consumes a reply, so later potential votes within it are censored.

The private capture contains 673,440 pairs of signed 16-bit samples, microphone average from slots 1 and 3 first, simultaneous electrical reference from slot 0 second. CRC, sample counts, unchanged boot, 900 submitted playback blocks, no clipping, no lost frames, no ducking and zero actual mutes were verified. The diagnostic build uses USB playback and does not reproduce radio scheduling or the original prompt before playback.

The electrical reference lagged the submitted source by about 55.5 ms including the initial RX block. The per-second lag varied by at most three samples across both passages. Direct waveform correlations were 0.789 and 0.828. The first fell short of the initial 0.8 alignment check. The independent 10 ms envelope correlations were 0.930 and 0.926. Report both diagnostics because the reference is filtered. The microphone and reference share the same hardware clock.

## What triggered

| Measurement | Passage 1 | Passage 2 |
|---|---:|---:|
| First captured owner | 7,600 ms | 18,620 ms |
| Vote capture | 8,220 ms | 18,780 ms |
| Time from first owner | 620 ms | 160 ms |
| Time from aligned electrical onset, approx. | 605 ms | 164 ms |
| Accepted sequence | 331 | 1383 |
| Three successive classifier scores | .974, .986, .982 | .944, .982, .982 |
| Spectral similarity at vote | .476 | .433 |
| Mic energy explained by frozen echo prediction | 96.7% | 96.6% |
| Residual RMS in PCM units | 148 | 102 |

Both votes came through the ordinary speech branch. It compares the spectrum of the residual with that of predicted echo. Both the current and running similarity were below 0.5. This branch does not require the residual to dominate the prediction. The classifier treated a small but structured residual as speech. Quiet lead-in microphone RMS was 6.6.

The first passage did not reproduce the exact timing. On the original sequence 321 the old run completed a three-frame positive streak and accepted similarity 32,499 / 65,536, just below half. On this capture the same sequence had eight positive frames. The earlier, higher similarities kept the running average above half and vetoed the vote despite instantaneous similarity .437. A break in the streak reset the average. The next three positives passed at sequence 331. The previous delay was measured to mute. The new times are decision timestamps only.

## Attribution and limits

Offline replay of the actual pair matched all 1,403 on-device actions. Explained energy is one minus squared prediction error divided by delayed microphone energy over the 60 ms voting window. For a separate diagnostic, a linear 384-tap acoustic transfer estimate from the opposite passage explained 97.3% and 97.7% of the two windows. Replacing the microphone with only that linear reconstruction gave **zero votes**. That estimate never entered the device or changed any detector parameter.

The trigger depends on detail missing from the linear reconstruction. The speaker dominates both windows, and the residual has energy near harmonics of the playback voice. Nonlinear speaker distortion or a changing acoustic path are plausible. The evidence cannot separate those from independent room noise or establish that a linear echo alone triggers the classifier. The immediate failure is the guard accepting high speech scores when the reference predicts nearly all microphone energy. Any future change should be evaluated on the saved controls alongside real interruptions, especially quiet speech over loud playback.

[Derived measurements and decision windows](evidence/wifi-flow-control.json) · [Capture](../scripts/flow_capture.py) · [Offline attribution](../scripts/flow_control_analysis.py)

The raw pair and full trace remain under the ignored private directory. The offline analysis uses the staged host library from the scoped qualification suite. No tuning or second physical run was performed.

The previous app was restored and verified by flash readback. Protected ranges were unchanged and the badge responded at its original volume of 100.
