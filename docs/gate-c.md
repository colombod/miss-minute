# Miss Minute 0.7.10 · Local conversation qualification

This bench test translates [C12 through C14](../contracts/README.md) into a repeatable, paid-model-free experiment for the Waveshare ESP32-S3-Touch-LCD-1.85B. It uses the real microphones, codec, analog speaker reference and speaker. The Mac plays the other voice and exchanges audio over USB in 60 ms batches. The local process runs the production conversation loop, local speech classifier, IMA codec, render receipts and paced-count logic. A closed-vocabulary adapter stands in for inference. No device credentials are passed to that process.

## Acceptance

The same instrumented image must pass [Gate A](gate-a.md) and [Gate B](gate-b.md). Gate C adds two checks at saved volume 80.

* During 303 seconds of continuous badge playback, independently locate 60 different two-second synthetic disturbances in microphone samples. Include ten each of impacts, key sounds, fan noise, clicks, modulated tones and rattles. Reject a single volume reduction, cut, missing stimulus or broken stream. A band-limited noise bed provides a timing signature. A match confirms the composite clip, without identifying every individual click.
* During a single 121.2-second conversation, receive all seven acoustic prompts, cut twice during overlapping speech, answer intervening questions, resume twice at the next number, play every number from 1 through 50 once, ignore a disturbance, then answer a final question. Each interruption must have an independently matched onset, a local mute, and a cut within 1.2 seconds. Gate B measures the separate 300 ms speaker-drive target under continuous speech. Reject stale output, repeated nonquiet microphone blocks, missing capture, clipping, loss or extra cuts.

The Mac generates both sides with local speech synthesis. A fixed clock opens each recognition window. The adapter compares microphone audio actually forwarded to the simulated provider against all seven templates. It uses the best acoustic match and requires a correlation peak at least ten times the median. Incorrect labels, missing audio and unexpected provider generations fail the run. The adapter answers using canned speech, takes both resume positions from the actual instruction issued by the conversation loop, and injects deliberately stale events on retired sessions. Each credited word requires seven or more voiced receipts, at least 90% coverage of the known voiced frames and an analog envelope cosine of at least 0.65. A completely unplayed number superseded at a cut is listed separately. A partly played word cannot simply disappear from the score.

[GateC.lean](../contracts/GateC.lean) checks state transitions and acceptance predicates. Replay instantiates the predicates on recorded aggregates. The proof assumes truthful measurements. It does not prove that the firmware implements every transition or that a human understood the words.

## Reproduction

Use the repository Python environment, the pinned Lean toolchain and installed backend dependencies. Run the offline suite with `sh contracts/check-voice.sh`. With the private fixtures present, the following commands play speech and sounds aloud. Use a verified app-only lab installation and keep the original backup. Never run two serial tests at once. The Mac's volume setting stays unchanged.

```sh
python scripts/gate_c_sources.py .private/gate-c-voice
python scripts/test_gate_c_loop.py
caffeinate -i python scripts/gate_c.py .private/gate-c-voice .private/session.json
caffeinate -i python scripts/gate_c_noise.py .private/challenge.json 20261216
```

Generate speech into a new directory only. Each acquisition requires a new output file. Use the Gate A and B procedures for separate fresh acquisitions. Restore the verified regular app after the bench tests. The regular image must omit the USB diagnostic command.

## What this establishes

The test measures electrical speaker drive and verifies the sequence of the known test audio. Levels are relative, without calibrated sound pressure. It cannot certify arbitrary voices, perceived stop time, semantic understanding, conversational quality, wireless transport, a deployed service, persistent memory or a Wrath handoff. No live model or human microphone trial belongs to this gate.

## Physical observations on 15 December 2026

The final instrumented app SHA-256 was `4a01863a7f63e5ff9a6855c5a1211e4db38248d42fc462c6cf0f3509b8e8e2f5`. The two qualifying conversations used the same generated speech and different boots. They retained all 54 words or answer clips at full voiced-frame coverage. The minimum analog envelope match was 0.963. On both runs, the first generated copies of eight and fifteen were cancelled before receiving any voiced playback credit. Both were heard on the analog reference in the correct positions after resuming. Each run ended with a reply to the question about what follows fifty.

| Boot | Count boundaries | Mute decisions after onset | Cuts received after onset | Stale event pairs injected |
|---|---|---|---|---:|
| d0111aa0 | 7 → 8, 14 → 15 | 178, 192 ms | 518, 1,052 ms | 9,715 |
| 84ccc998 | 7 → 8, 14 → 15 | 173, 176 ms | 453, 456 ms | 9,748 |

Neither [session](../contracts/evidence/gate-c-0.7.10/session.json) nor [repeat](../contracts/evidence/gate-c-0.7.10/repeat.json) reported any leakage of retired audio, duplicate nonquiet forwarded blocks, additional cuts, microphone queue losses or clipping. The longest observed host service times in the synchronous USB response path were 7.1 and 6.1 ms. The [noise challenge](../contracts/evidence/gate-c-0.7.10/challenge.json) used a fresh seed. All 60 stimuli aligned above 18.5 against a minimum of 10. All 15,138 playback frames were submitted with no reductions or cuts.

[Gate B](../contracts/evidence/gate-c-0.7.10/speech.json) recorded 20/20 timely speaker drops and 20/20 cancellations within 1,200 ms. Median, interpolated p95 and maximum speaker-drive delays were 192, 264 and 268 ms. The corresponding cancellation delays were 456, 1,052 and 1,069 ms. All [three controls](../contracts/evidence/gate-c-0.7.10/noise.json) passed.

## Failures and changes

The earlier 0.7.9 diagnostic recorded 19 reductions and 17 cuts during a noise run, including events outside scheduled windows. The build had changed on disk before scoring, so this diagnostic is excluded from qualification. The new detector keeps its overlap logic active through short gaps following selected output and rejects unsupported VAD during that interval. During active playback it requires simultaneous low-frequency evidence along with repeated votes. During electrically quiet gaps it can also accept two consecutive frames with energy distributed across at least four bands. A single isolated impulse cannot use that path.

An early candidate played only 12 of 22 frames of fifteen and resumed at sixteen. The paced-count estimator now compares acknowledged voiced frames to offered voiced frames for the trailing word. It still estimates word boundaries from pauses. It cannot know the future length of a word that has yet to be fully generated. A subsequent candidate correctly restarted fifteen but still played part of it before the cut and failed the stricter acoustic check.

The [first trial on the final firmware](../contracts/evidence/gate-c-0.7.10/lost-input.json) lost two 10 ms input blocks despite correct resumes. That trial remains rejected. A second passed. The host then moved acoustic matching outside the synchronous USB response path before the two consecutive qualifying runs. The cause of the earlier loss remains uncertain. A separate [303-second replay](../contracts/evidence/gate-c-0.7.10/diagnostic-replay.json) of a previously failing volume-65 track passed with zero reductions and zero cuts. That replay is separate from the fresh Gate A sequence.

[Gate A](../contracts/evidence/gate-c-0.7.10/gate-a.jsonl) passed both intentional interruptions on boot `e7cd853b`, then three fresh 303-second tracks on boots `6123c66c` (65), `ac464e8a` (72) and `81bdf99d` (80). All three had 15,138 full-gain frames, zero reductions, zero cuts, and zero dropped microphone blocks.

## Offline evidence replay

Set `LEAN` to the Lean executable from the pinned toolchain and use the repository Python environment.

```sh
python scripts/replay_gate_c.py contracts/evidence/gate-c-0.7.10 firmware/build-acoustic/miss-minute-agent.bin
PYTHONPATH=scripts python -m unittest test_acoustic test_gate_a test_gate_b test_mic_timing test_gate_c
```

Replay requires the exact archived lab binary. It checks the A and B records, both conversations, the generated noise hashes, the speech manifest and Lean predicates. The verifier tests also require rejection of the earlier dropped-input record. The archived results contain measurements and script labels, without raw microphone recordings.

## Restored app

The regular 0.7.10 binary SHA-256 was `0b9669ced7137afd2094623c5aacae11252b01b66fe4db89d5dc1e50853db3e9`. Its flash readback matched and protected regions were unchanged. It omitted the ROOM instrument. Boot `27e94f5c` stayed stable and reported volume 80 and `MMA1 NET 1 1 1` on poll two. These flags describe saved configuration, network readiness and gateway mode. They do not prove cloud reachability. The backend changes ran locally and have not been deployed.
