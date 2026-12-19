# First controlled GPT Live Wi-Fi test

15 December 2026 · **Failed** · [Badge measurements](../contracts/evidence/live-0.7.11/first.json)

Production deployment `dpl_G4HHRJAEMtCDnJtkQdkE9DaHywEp` replaced `dpl_6exxipyiSGMvyxLS3wdbbQMzrdJ4`. All 38 deployed source hashes matched. The changed sources were lib/live.mjs, lib/vad.mjs and lib/count-progress.mjs. TypeScript and 64 backend tests passed before deployment.

One authenticated badge conversation ran for 106.685 seconds over Wi-Fi on boot `41261230`. A temporary metering app used the ordinary duplex path with lab mode enabled for GPT Live 1.1. Lab mode bypassed memory and agent actions. USB carried control and measurement data. The Mac played the existing acoustic prompts through its speakers. No user spoke scripted lines. Vercel reported three model-ready events as the conversation replaced upstream sessions at cuts. A single physical conversation can incur multiple model session charges.

| Badge time | Observation |
|---|---|
| 3.092 s | Asked for 1–50 at one number per second. Output began around 8.18 s. |
| 14.060 s | Asked two plus two over the count. The local mute decision took 180 ms, low speaker reference 220 ms and confirmed cut 560 ms. The answer was four. |
| 21.883 s | Requested resume. The first generated number was 6, also recognizable just before the cut. |
| 32.415 s | Asked how many days are in a week. Microphone correlation ratio 18.25 with active speaker reference. No mute or cut in the next 2.5 seconds. The badge continued counting without answering. |
| 69.100 s | A local reduction and subsequent 69.400 s cut had no scheduled prompt nearby. Cause unknown. |
| 71.230 s | Requested continuation through fifty. Output resumed at 32 and reached 50. |

The two Vercel checkpoint estimates and first generated numbers agreed at 6 and 32. Local segment-by-segment Whisper transcription of the selected output also recognized 6 and 32 immediately before the respective cuts. Those were potentially partial words. No claim of exact next-number continuity is warranted. The first question got a correct response. The second did not. No additional paid trial was run.

Timing uses independent microphone correlation with the acoustic prompts and the electrical speaker reference, sampled in 10 ms bins. A low interval requires ten consecutive bins under 16% of the preceding 200 ms median, with a two-count floor. Counting pauses can affect that metric. The badge reported no queue losses, front-end underruns or playout gaps. These counters do not establish perceptual quality. The connection ended with code 1006 at 5,331 frames when the harness stopped, matching the device frame count.

The measurement image SHA-256 was `cc15411f5f9567007aa04e9270c8bb3a7f221943da3c0111474df6ed8765cd60`. The regular image was restored with full app readback and protected-region checks. Boot `0fa75957` was online with pairing intact, two saved networks and volume 80. The test kept raw microphone data in memory only. The local output trace is private.

For the next diagnostic, capture time-aligned local spectral votes, hardware reference, voice activity and rendered receipt counts around both requested and unprompted cuts. Use offline replays first. The current trace cannot isolate a single cause for the missed or unsolicited interruption.

## 16 December · Offline regression candidate

No new hardware run or provider session. The firmware compiled in an isolated ESP-IDF 5.5.4 container with networking disabled. Candidate app SHA-256 `96a1de2225035db99065c8d0b84800bd455fd44a0985128f37a9e1ee51664359`. Production and the installed image remain unchanged.

Two failure modes appeared in the code. The startup window counted sufficiently loud reference blocks, making its duration depend on gain. Once it expired, the synchronous echo check retired. Startup now counts selected output frames. Normalized microphone/reference correlation continues throughout playback and vetoes a new synchronous spectral vote. A separate path compares the delayed AFE output with its own reference history. It fits the strongest lag and an adjacent tap to remove correlated energy for classification only. It requires VAD and three independent voiced observations in six ticks, including the current tick. The two paths have different delays. A match on the raw channels does not discard an earlier near-end utterance.

### Adaptive quiet detection

The badge learns 17 raw microphone band floors and one post-AFE floor during a wireless call. It rejects speech, playback and its tail, muting, nonquiet electrical reference, FIFO starvation and zero-filled audio. After six settling ticks it needs 12 consecutive eligible nonzero frames. It uses the fourth lowest value per block and smooths upward by a quarter and downward by half. No sample history persists between calls. If the AFE outputs only zeros during silence, calibration remains at its fallback.

The periodic voice detector starts at 55 RMS units. After calibration it uses three times the local floor bounded to 25–160. The delayed reference adds a separate floor of 0.45 times its RMS capped at 55. Room adaptation alone caused 49 false reductions in the quiet-room simulation. The additional reference floor eliminated those failures. The fast spectral path also rejects individual bands within three times the measured background. The server confirmation rules remain unchanged.

Host tests exercised a quiet, loud, then quiet sequence with isolated spikes. A weak harmonic signal was detected in the quiet periods, rejected during the loud period and detected again on recovery. A stronger signal remained detectable. The volume replay below starts from a simulated quiet calibration. Its background does not represent every room.

### Silent replay

Run `HOST_ONLY=1 LEAN=.private/lean-4.36.0-darwin_aarch64/bin/lean sh contracts/check-voice.sh`. The two live replays require private local fixtures. Check for the printed volume and checkpoint results as the script skips absent fixtures. For sensitivity analysis compile `c++ -O2 -std=c++17 scripts/test_volume.cpp -o /tmp/mm-vol` and pass the prompt gain as a decimal argument. It returns failure for any latency over 300 ms or any speaker-only reduction.

The host mixed the saved 12 kHz speaker selection with the two prerecorded question clips at their scheduled times. The model uses 101 linear reference levels including silence, three direct delays of 1, 5.125 and 11 ms, one reflection, a fixed 100 ms AFE delay, 10% residual echo and VAD forced high. These are signal levels, not calibrated codec settings or human speaking volumes. The full speaker-only track had zero local reductions in 303 runs. A more sensitive candidate produced 19 and was discarded.

| Prompt multiplier | Local decisions within 300 ms | Latest decision |
|---|---:|---:|
| 0.075 | 490/606 | 860 ms |
| 0.10 | 576/606 | 360 ms |
| 0.14 (default) | 606/606 | 300 ms |
| 0.20 | 606/606 | 300 ms |
| 0.28 | 606/606 | 300 ms |

All 3,030 mixtures triggered within one second from clip start. The simulation tests the local decision, excluding codec drain, on-chip scheduling, the real AFE, server confirmation and live model behavior. The two clips were used during development. This is regression coverage rather than independent acoustic qualification. The original cause of the 69.1 s reduction is unknown. A physical comparison requires synchronized measurements of the reference, VAD, local votes, receipts and cut timing.

### Count continuity

Each paced region now tracks its own ordered playback receipts. A missing prefix blocks advancement through later regions. The resume estimate requires seven credited voiced frames and either 90% duration coverage or 75% duration with 90% of offered energy. The latter accommodates a faint ending and never creates a delivery receipt. The parser retains a recognized endpoint across replacement sessions. The Lean model checks the evidence rules. It cannot establish that a listener identified the number.

The reconstructed recording omits the duplicate six and thirty-two, supplies numeric transcripts and assumes receipts for selected frames. With zero and four additional unacknowledged quiet frames at each cut it estimates 7 and 33 next, then ends at 50. The original unsent tails and receipts are unavailable. A missing strong ending still causes a conservative repeat. The older physical fixture retains its original next-number estimates of 6 and 13.
