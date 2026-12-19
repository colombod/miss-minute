# Miss Minute 0.7.9 · Gate B

Passed the local external-speaker qualification on 15 December 2026 on the Waveshare ESP32-S3-Touch-LCD-1.85B. The physical microphone and speaker ran simultaneously. A Mac played two prerecorded phrases alternately, 20 times in one 111-second session. A local simulator supplied the badge's speech through USB with the existing speech classifier. No paid inference or manual conversation occurred.

## Measured result

Boot `20e6f232`, badge volume 80, Mac file amplitude 0.25, unchanged system volume. All 20 incoming phrases were independently aligned against badge microphone samples. All 20 interruptions reached low speaker output by 300 ms, exceeding the requirement of 19. All 20 received cancellation within 1,200 ms. There was no observed return to full gain before cancellation.

| Time after external onset | Median | p95 | Maximum |
|---|---:|---:|---:|
| Local mute decision | 140 ms | 221 ms | 222 ms |
| Speaker reference low | 178 ms | 264 ms | 271 ms |
| Confirmed cancellation at device | 464 ms | 1,061 ms | 1,062 ms |

The microphone clock is the timing origin. GCC-PHAT locates the external waveform without using either speech detector. The reference must fall below 16% of its preceding 200 ms median for ten consecutive 10 ms bins after the local decision, with a two-count floor. Control messages have a 20 ms grid. The quiet metric measures electrical speaker drive. The 300 ms threshold applies to that drop. It does not certify cancellation within 300 ms or measure perceived loudness.

All three two-second noise clips with a modulated tone, impacts, clicks and a band-limited noise bed were located with correlation ratios of at least 17.1 against a minimum of 10. None lowered playback or caused cancellation. Both tests had zero clipping, lost frames, queue failures, receipt loss, AFE underruns or playout gaps. This is a relative playback level, without calibrated SPL. The two speech clips informed tuning. Unseen speakers, real conversational speech, different rooms, Wi-Fi latency, multi-turn context and paid models remain outside this result.

## Implementation and regression

A 512-point transform measures simultaneous microphone and hardware reference energy. The firmware compares multiple speech bands with the badge's measured echo levels. It requires two observations, allowing one intervening tick between strong observations. A low-frequency vowel can contribute evidence when its neighboring bands are active. An isolated tone cannot trigger the low-frequency path. The local decision mutes queued audio through the codec while capture continues. Without renewed evidence the hold expires after 25 ticks, followed by a short DMA drain. The existing remote speech decision remains responsible for cancellation.

Earlier candidates produced unwanted attenuation, unverified noise alignment and 18/20 or 16/20 timely stops. The noise generator now includes a known 1,700–3,600 Hz noise bed because weak alignment could not establish acoustic delivery. The correlation floor and timing thresholds were retained.

On the final candidate the first three-boot regression failed at volume 80 on boot `abde14f9` with three unwanted reductions and two stops. This remains unexplained. Two shorter replays and a complete 303-second replay of the failed track were clean. No firmware or threshold changes were made between this failure and the fresh sequence. The next three independent boots using seed 151205 passed consecutively, including 15,138 full-gain frames each, zero unwanted reductions and zero cuts.

| Boot | Volume | Track |
|---|---:|---|
| 3fd89d69 | 65 | Samantha |
| e62babe2 | 72 | Daniel |
| 2b2ac05b | 80 | Karen |

[Timed speech](../contracts/evidence/gate-b-0.7.9/speech.json) · [Noise](../contracts/evidence/gate-b-0.7.9/noise.json) · [Gate A regression](../contracts/evidence/gate-b-0.7.9/gate-a.jsonl) · [Earlier failed sequence](../contracts/evidence/gate-b-0.7.9/earlier-failed-sequence.jsonl)

## Reproduction

The instrumented app SHA-256 was `6723ef1ad281a0da1ec96b29e94673dcdf8ccc43bc4d229756782827e7447262`, runtime ELF prefix `d51c427d`. The regular image SHA-256 was `ce3d9999b085e41ccea8043b2cbb1f475e77e859d9368d79c20ff62de332aa05`. They share the implementation. Only the diagnostic image with ROOM telemetry underwent the timed tests.

Run the following offline from the project root. Python checks the measurements and identities. Lean checks the timing predicate, count and the three-run acceptance rule from the supplied data. These proofs assume correct instrumentation. They do not prove physical acoustics or firmware equivalence.

```sh
export LEAN=.private/lean-4.36.0-darwin_aarch64/bin/lean
e=contracts/evidence/gate-b-0.7.9
app=.private/frozen-gate-b-0.7.9/instrumented.bin
.private/tools/bin/python scripts/replay_gate_b.py "$e" "$app"
.private/tools/bin/python scripts/replay_gate_a.py "$e/gate-a.jsonl" "$app"
PYTHONPATH=scripts .private/tools/bin/python -m unittest test_gate_a test_gate_b test_acoustic test_mic_timing
```

With the matching backed-up lab badge, unchanged volume 80, local Mac speakers audible, and private speech fixtures available, run `caffeinate -i .private/tools/bin/python -u scripts/gate_b.py NEW_DIRECTORY`. This plays aloud and measures the badge microphones, retaining only aggregate diagnostics. Tap to stop. Use the [Gate A procedure](gate-a.md) for a fresh regression with new sources. Restore the regular image and verify protected ranges, boot, volume and network afterward.
