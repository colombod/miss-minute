# Speaker-only regression on the 1.85B

16 December 2026 · USB-only ESP-SR normal nonlinear processing · [Timing definitions and prior A/B trial](dsp-ab.md)

## Final results

**The startup regression is fixed in the candidate. The complete speaker-only gate remains open.** With the final build, all four [synthetic controls](../contracts/evidence/speaker-guard/synthetic.json) passed on the actual badge, including the two previously failing paths with identical input hashes. None of six physical recording replays triggered during startup. Two replays of the same recording triggered at the end. Consequently eight of ten final speaker-only controls passed. These controls are not ten independent acoustic recordings.

| Final capture | Untrimmed / trimmed speaker-only | Ordinary questions | Quiet questions |
|---|---|---|---|
| [First count](../contracts/evidence/speaker-guard/final-tail-event.json) | 9,940 / 9,360 ms reductions | 220 / 60 ms | 1,260 / 280 ms |
| [Repeat count](../contracts/evidence/speaker-guard/final-count.json) | Both clear | 220 / 60 ms | 460 / 280 ms |
| [Softer independent count](../contracts/evidence/speaker-guard/final-holdout.json) | Both clear | 220 / 40 ms | 1,260 / 300 ms |

Both late events came through the periodic path during the scheduled silent pad, with the trimmed event on the final frame. The first recording lacks detailed per-frame ambient and electrical levels. The same stimulus on a new recording did not reproduce it. Do not classify it as ambient speech or echo without evidence. The two forms of that recording remain failures. Do not discard end-of-clip decisions or disallow normal user interruptions during pauses.

All sixteen final replays reported zero queue losses and AFE gaps. The largest per-run p95 coordinator service time was 30.511 ms. Ordinary clips were required to trigger within 300 ms, quiet clips within 1,500 ms. The latter is a diagnostic bound for this experiment. Clip timings include the source’s leading silence. Audio input is processed by the actual ESP32-S3 AFE, with locally injected test speech and simulated playout during replay. These are not measurements of electrical quiet after someone speaks. There were no paid calls.

## Why it fired

The [before run](../contracts/evidence/speaker-guard/baseline.json) reproduced the false reduction at 940 ms. The [numeric trace](../contracts/evidence/speaker-guard/onset.csv) reconstructs the decision using the raw microphone mix, the electrical reference, actual ESP-SR output and device VAD. Reconstruction matched the device's reduction flag on every frame. The raw spectral branch did not fire. At 900, 920 and 940 ms the delayed signal matched the reference, yet enough periodic energy remained after a two-tap fit to count as three speech votes. Attributing the event to the delayed path is supported by replay. Its underlying acoustic cause cannot be established from periodicity alone.

The [changed detector](../firmware/main/duplex.hpp) uses a nine-bit history. When a reference match or appreciable delayed speaker energy is present, each periodic vote requires at least two low-band excess observations from four to eight frames earlier. The window covers the measured AFE delay and the detector's analysis window. The low and mid bands use the existing room estimate, plus reference-relative margins. The thresholds are empirical for this hardware. The test only qualifies new local reductions. It does not erase outgoing audio, mute the microphone, change the VAD or extend a fixed blackout.

A [second failure](../contracts/evidence/speaker-guard/before-cold-reset.json) exposed a clock mismatch. During convergence, the immediate veto discarded votes but still accumulated loud raw evidence. The delayed path used that evidence as the veto expired. The [room](../contracts/evidence/speaker-guard/echo-room.csv) and [fan](../contracts/evidence/speaker-guard/echo-fan.csv) traces both show this at 740 ms. The final change clears the raw history along with the vote history during cold start, on loss of playback and on a cut.

## Evidence boundaries

The initial comparison used lab images `8c95302b57da` and `084f8256e05b`. Both ran the normal profile with filter length 4 and 96 ms VAD minimum. The same in-memory recording survived the image change on the host. SHA-256 verified identical PCM for all four pairs. The [first fix](../contracts/evidence/speaker-guard/candidate.json) removed the false reduction. Ordinary timings stayed at 220 and 60 ms. Quiet timings stayed at 1,040 and 280 ms. The original source recording was not saved.

The first fix's [independent count](../contracts/evidence/speaker-guard/holdout.json) produced no speaker-only reduction. One quiet clip took 1,720 ms, exceeding the 1,500 ms comparison limit. During that question no periodic frame was blocked by the new guard. The first VAD indication was at 1,020 ms. The event appears in the complete reduction list. A null latency in a score means no event inside the scoring window.

The final lab image `4ee934ffbf4a` runs normal NLP for FDNORMAL replays. The regular build retains its previous suppression default. Raw audio remains in memory. Scores measure local decisions from injected clip starts, not human interruptions or physical speaker stop time. A pass in replay cannot demonstrate absence of false interruptions in all rooms.

## Reproduction

Build the isolated app with `sh scripts/build_dsp_ab.sh` and use the identity-bound app-only installer with a verified backup and rollback image. The test runner requires a private result directory and local PCM fixtures. Run `scripts/speaker_guard.py DIRECTORY --synthetic` for the four silent controls. The flags `--count` and `--holdout` each play a ten-second count on the badge and run four silent comparisons. The unchanged and trimmed variants share the same recording.

To compare across two images, first compile `scripts/trace_speaker.cpp` against the detector under investigation as `DIRECTORY/trace`. Start the runner without flags on the baseline. Once USB is released, install and verify the candidate before creating `DIRECTORY/candidate.ready`. It waits at most thirty minutes in RAM. The CSV host reconstruction depends on the detector revision used at compilation. The paired input hashes and measured device flags are authoritative.
