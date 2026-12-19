# Audio handoff after interruption

16 December 2026 · Offline validation for the [failed Wi-Fi trial](second-live-test.md)

## Result

Two consecutive physical runs passed on different boots at badge volume 80. The scripted replies were “Four”, “Green”, “Seven days” and “Fifty one”. The badge rendered 1–50 once in each run, with resumes 7 → 8 and 14 → 15. Both noise challenges overlapped playback. There were no extra mutes, false cuts, duplicate nonquiet microphone frames, stale replies, lost capture blocks, playout gaps or clipped samples.

| Evidence | Local mute after prompt | Cut confirmed at badge | Backlog cleared after ready |
|---|---|---|---|
| [6ccaa588](../contracts/evidence/handoff/aligned.json) | 188 / 196 ms | 508 / 1,056 ms | 780 / 900 ms |
| [fabd719f](../contracts/evidence/handoff/confirm.json) | 189 / 192 ms | 449 / 1,052 ms | 780 / 900 ms |

Timing uses correlated prompt onset and 20 ms frames. Local mute is a control decision, not a calibrated measurement of acoustic silence. A confirmed cut arrives later. The second cut still takes about a second. All four question transfers retained both ends and drained before recognition. The separate host suite passed 68 backend tests, 36 Python tests, C++ checks, Lean checks and 606 simulated speech cases. Run `python scripts/check_handoff.py` with the project Python environment and LEAN pointing to the pinned binary to recheck the two aggregate records.

This qualifies the offline scenario only. The live failure did not retain raw audio. These reproductions cannot prove what GPT Live received in that earlier call. The actual provider, WAN latency, spontaneous human speech and sustained noise rejection remain outside this result. The backend and firmware changes are local.

## Reproduction and change

The original test opened the next session immediately and searched audio across session boundaries. The replacement now waits 42 or 60 badge ticks (840 or 1,200 ms). The first approximates the observed 830 ms. Only PCM sent to the replacement can match. The whole question, its first 800 ms and its final 800 ms must each score at least 10 against the waveform. The queue must empty before recognition. The simulator still injects obsolete audio and transcripts from retired sessions.

The old 480 ms lookback could discard the first half of a question when agreement arrived a second after onset. The duplex gate now retains up to 60 filtered frames, matching the 1.2 s interruption budget. The replacement takes the current frame and unsent tail once. A tap discards the queue. With 20 ms frames the previous 18 ms send interval recovered only about 110 ms of debt per second. During replacement only, allow up to four frames per tick with a 5 ms pacing interval and one batch of jitter allowance. Normal pacing resumes on drain. No new socket is opened just to prepare for a possible interruption.

Lean checks FIFO order and the change in queue depth when four slots are available. Backend tests check actual slots, frame identity, the full lookback, late agreement, and a tap during startup. Lab-only logs distinguish handoff depth, nonzero frames, drain and provider audio received before the transcript guard. The guard still blocks unprompted output. No PCM or transcript is logged by these diagnostics.

## Bench

The Mac plays prerecorded prompts. The badge processes microphone input using the wireless near-end selector and room estimator. USB carries the usual three-frame batches to a local process running the backend with a simulated provider. The provider has scripted answers and uses the backend checkpoints. Speaker evidence comes from receipts and the electrical reference. No credentials or paid inference are used by the harness. Audio from the microphone remains in memory.

| Run | Result |
|---|---|
| [Initial](../contracts/evidence/handoff/session.json) | Rejected. 97 lost input blocks, missing second question and a noise cut. |
| [Pipelined USB](../contracts/evidence/handoff/pipeline.json) | Rejected. Zero losses, second cut 1,058 ms after onset, question missing with 480 ms retained. Partial 15 followed by 15. |
| [Longer lookback](../contracts/evidence/handoff/extended.json) | Rejected. Both questions matched, then the noise challenge caused an extra cut. |

The test firmware now overlaps USB response time with microphone processing and consumes the reply before the same playout decision. A weak periodic signal needs support above neighboring speaker leakage. A stricter variant failed 22 of 606 simulated speech cases and was discarded.

[Three-frame pacing](../contracts/evidence/handoff/spread.json) passed the conversation checks with the revised filter, including exact resumes at 8 and 15 and the question after fifty. It failed the additional drain check. At tick 1812 the replacement had 120 queued frames and only 57 ticks until recognition. Even three sends per tick can retire at most 114 extra frames by then. Drain occurred at 1881, twelve ticks late. The new sender allows four per tick only while catching up. A regression test covers this observed interval. The local adapter accepts these bursts. Acceptance by GPT Live remains unverified.

[Bounded sender](../contracts/evidence/handoff/bounded.json) passed. The [repeat](../contracts/evidence/handoff/repeat.json) successfully transferred both questions but failed on a partially rendered 15 and a noise cut. In both tests, queued frames emptied 780 and 920 ms after readiness, before recognition. In a separate diagnostic capture, a soft vowel had consecutive 20 ms frames with 187 and 226 counts in the third band while the electrical reference was quiet. The first frame lacked a single 200-count peak above the floor. The revised detector accepts adjacent peaks under a quiet reference while retaining the two-frame, four-band and total energy checks. During concurrent noise and playback, energy in the second speaker band raised the microphone bass floor even when the first speaker band was weak. The revised raw microphone vote accounts for this leakage. Both measured cases are regression tests in scripts/test_duplex.cpp.
