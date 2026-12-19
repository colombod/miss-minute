# End-of-playback gate · 16 December 2026

## Result · Passed on the physical badge

All 21 offline replays passed on 16 December, using ESP-SR normal suppression. Zero unprompted reductions in ten speaker-only controls, zero reductions in two separate injected fault cases, and 15 of 15 question checks within bounds. A host reconstruction agreed with the on-device reduction flag across 10,376 replay frames. All replays reported zero queue losses and AFE gaps. Per-run mean coordinator service was 17.16–18.05 ms per 20 ms frame. The highest p95 was 30.73 ms. No Wi-Fi or provider traffic was included in these timings.

| Evidence | Speaker only, full and trimmed | Ordinary clip delays | Quiet clip delays | Speech in pause |
|---|---|---|---|---|
| [Count](../contracts/evidence/tail-gate/count.json) | Clear / clear | 220, 60 ms | 1,260, 280 ms | 60 ms |
| [Repeat capture](../contracts/evidence/tail-gate/repeat.json) | Clear / clear | 220, 60 ms | 1,260, 280 ms | 60 ms |
| [Softer count](../contracts/evidence/tail-gate/holdout.json) | Clear / clear | 220, 40 ms | 1,280, 300 ms | 60 ms |

The [silent suite](../contracts/evidence/tail-gate/silent.json) covers direct echo, room reflections, fan noise and delayed echo, plus the two injected faults. In the 500-frame fault, the previous periodic rule voted at 9,940 through 10,000 ms. In the 468-frame fault it voted at 9,300 through 9,360 ms. The revised detector blocked both bursts. These are constructed comparisons, not an exact replay of the missing raw recording. No paid calls were made. This gate establishes local behavior for the tested samples only.

Run `PYTHONPATH=scripts .private/tools/bin/python -m unittest test_tail_gate` to recheck the saved evidence, including rejection of the earlier late event. The regular firmware was restored after the lab run. The fixes remain in the workspace.

## Failure and change

The [earlier failed control](../contracts/evidence/speaker-guard/final-tail-event.json) shows periodic speech votes at 9,940 ms in the full replay and at the final 9,360 ms frame in the trimmed replay. Neither was a raw spectral trigger. Only aggregate events survived. The raw audio and per-frame reference from that particular recording do not exist, so its physical cause cannot be established.

The old detector allowed periodic AFE output alone to start a local reduction as soon as the delayed electrical reference dropped below its activity test. A speaker can become quiet before the echo canceller finishes processing that sound. A host test reproduced the unsafe behavior with silent microphones and a periodic processed signal. The [revised rule](../firmware/main/duplex.hpp) requires at least two raw microphone observations above the room and speaker margins in the aligned 80–160 ms history even in pauses. The detector still needs three eligible frames in six and a current vote. No new timer is used. It neither discards microphone audio nor changes ordinary listening. The fast spectral path and the existing VAD settings are unchanged.

[Lean](../contracts/GateD.lean) checks that the rule is unchanged while the reference is active and blocks uncorroborated onset even with stale prior votes. A [C++ regression](../scripts/test_duplex.cpp) checks silent raw input, a single impulse and sustained independent speech. These checks cover logical rules, not acoustic performance.

## Device procedure

The USB-only lab image SHA-256 is `a772469ee8fadcd6f552d84e37aec343f498442a0e84c825ac135173b059eff5`. It omits network initialization. The regular image build was checked separately for absence of the fault command. All scored replays use ESP-SR normal nonlinear processing, filter length 4 and 96 ms VAD minimum. Capture uses the default profile and does not attenuate the stimulus. Only the pre-AFE microphone mix and synchronized electrical reference from that capture supply replay input. No raw microphone recordings are stored.

Run [tail_gate.py](../scripts/tail_gate.py) with a fresh private directory and the cases `silent`, `count`, `repeat`, `holdout` in order. Use the existing identity-bound backup and app-only installation process. A trace executable built from [trace_speaker.cpp](../scripts/trace_speaker.cpp) in that directory enables per-frame numeric host reconstruction. The three acoustic cases each play ten seconds of local audio. All remaining passes have the physical codec closed. Boot identity must remain constant within each group. Each trial is logged before acceptance, including failures.

The ten ordinary negative controls are four synthetic echo paths plus untrimmed and trimmed replays of each of the three acoustic recordings. They require zero rising reductions, including the last frame. Two additional lab-only FDTAIL cases simulate a periodic signal in the last six processed frames with VAD asserted while both raw inputs are zero. Bit 7 records how the previous periodic rule would vote without affecting the device. The fault tests require that rule to vote on the last frame and the candidate to remain quiet. These deliberately constructed faults demonstrate the logic change. They are separate from physical evidence.

The question clips are added to the recorded microphone channel alone. The speaker reference must be active during both overlaps. Two ordinary and two quiet interruptions must be detected in order within 300 and 1,500 ms respectively. The pause test adds a question 100 ms after the end of the last 20 ms reference block above RMS 20. The limit is 300 ms. Local reduction times are measured from clip start to the end of the first asserted device frame. They exclude electrical decay, network latency and provider confirmation. The fixture marks frames as selected throughout, including the silent pad.
