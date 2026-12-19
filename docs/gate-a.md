# Miss Minute 0.7.8 · Gate A

Passed on 15 December 2026 on the Waveshare ESP32-S3-Touch-LCD-1.85B. This qualifies simultaneous physical capture and playback under speaker-only conditions on the instrumented build. USB and a local simulated provider replaced Wi-Fi transport and paid inference. No human conversation was needed.

| Boot | Offline voice | Volume | Elapsed ms | Full-gain frames | Captured 10 ms blocks | VAD-positive ticks | Mic / reference peaks |
|---|---|---:|---:|---:|---:|---:|---:|
| 02a1f448 | Samantha | 65 | 303042 | 15138 | 30300 | 24 | 5935 / 632 |
| 63b4f648 | Daniel | 72 | 303041 | 15138 | 30300 | 261 | 10024 / 1200 |
| e451a873 | Karen | 80 | 303042 | 15138 | 30300 | 34 | 13852 / 1569 |

Each independent boot completed 15,150 ticks including startup. Each delivered 302.76 seconds of uninterrupted 20 ms frames including natural speech pauses. Every run had zero RX drops, TX overflow, lost receipts, playout gaps, lost playout ticks, AFE underruns, near-rail samples on either microphone or reference (absolute value ≥ 32760), attenuations and cancellations. Each produced 9,468 AFE fetches. RX and TX ran in separate tasks on core 0 and the coordinator ran on core 1. The test restored volume 80 after every run. VAD activity alone did not stop playback.

## Scope and history

The lab and regular images share the audio implementation. The instrumented image adds the ROOM command, measurement code and temporary volume selection. Only the lab image underwent the three physical runs. These are digital submission and capture metrics with a physical ADC reference and live microphones. They do not measure perceived sound quality, acoustic stop latency or network reliability.

- Instrumented app SHA-256 `9dc20a77e4d9c05c8a0675e5d6eb3e52252b5eab3dbe90a5f91932c7c420c459`. Runtime ELF prefix `b4b27b7a`.
- Regular app SHA-256 `807348ab317b3090722f361290819204c3f8d47671b2339cf7d36572480ed62f`. The regular image excludes ROOM.
- [Aggregate evidence](../contracts/evidence/gate-a-0.7.8.jsonl) contains one positive control and three consecutive trials. Input hashes were fixed before testing using seed 151203 and fresh offline speech. No microphone audio was persisted.

An earlier candidate stopped twice on the second track at 600 and 244680 ms. A comparison that marked correlated input as echo also blocked deliberate speech. Restricting that comparison to new volume reductions restored the control, but a subsequent trial stopped at 232200 ms. All failed series were discarded from the qualifying sequence. The final image passed 48 and 24 seconds of regression playback covering the problem passages before the fresh sequence.

The final decision requires five sustained 20 ms ticks with mean power of at least 150² and three consecutive VAD-positive ticks. A correlation above 0.22 in magnitude with a speaker reference delayed 80–112 ms can veto a new reduction for weak processed audio. This additional check leaves the outgoing signal and active holds alone. The older cold-start check remains separate. These are empirical settings for this badge.

Early soft and mixed-phrase controls had missed or late stops. The fixed positive control injected the same follow-up twice at the ADC boundary, at twice the soft fixture amplitude (640 counts RMS). On boot de43973a the local volume reductions began at 200 and 260 ms, and the cancellation controls arrived at 900 and 1020 ms. This checks re-arming only. Normal-volume human interruption within 300 ms, environmental noise rejection and multi-turn continuity remain unqualified. Paid calls remain off.

## Verification

Run the following from the repository root with the archived instrumented app available. The Python check rejects incomplete evidence and bind failures. Lean checks the supplied measurements against the formal predicate. The proof assumes truthful instrumentation and does not model acoustics.

```sh
export LEAN=.private/lean-4.36.0-darwin_aarch64/bin/lean
PYTHONPATH=scripts .private/tools/bin/python -m unittest test_gate_a test_acoustic test_mic_timing
.private/tools/bin/python scripts/replay_gate_a.py contracts/evidence/gate-a-0.7.8.jsonl .private/duplex-research/9dc20a77e4d9c05c8a0675e5d6eb3e52252b5eab3dbe90a5f91932c7c420c459.bin
```

For a new qualification, use an unused directory and seed. Generate sources with `scripts/gate_a_sources.py DIRECTORY SEED` using installed Mac voices and ffmpeg. Build with `sh scripts/build_acoustic.sh` and use the project's backup-verified app-only installer. With the matching badge connected and the private calibration fixtures present, run `caffeinate -i .private/tools/bin/python -u scripts/gate_a.py DIRECTORY`. The speaker will play aloud. A tap stops the run. The runner requires the positive control and three new boot IDs in order, and stops on failure. Replay the resulting JSONL with the matching image. Restore the regular image and verify protected ranges, boot, volume and network after testing.
