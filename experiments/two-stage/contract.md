# Two-stage voice interruption qualification

Started 2026-12-16 19:23:59 UTC. Design closes 19:38:59, implementation closes 20:08:59, offline closes 20:23:59, absolute stop 20:53:59. Earlier completion permitted. One fixed candidate. An exclusive marker consumes the single evaluation before reading any scoring samples. Any failure blocks hardware. No paid calls.

## Candidate

Estimate a 64 ms linear speaker path from the opening 1.5 s of playback without near speech. Apply a causal prediction error detector to that path. Suppress stationary spectral power using prior frames and reject residuals that still track the predicted speaker. Keep the existing periodicity, level and duration requirements on cleaned frames. An archived hardware echo veto blocks opening a ticket. One local ticket freezes the unsubmitted suffix at a known boundary. Capture and codec processing continue. Each output epoch ends at most once. Explicitly require new playback before rearming. A muted speaker never counts as evidence.

A fresh sustained Silero decision on the independent archived front-end lane with vetoed frames blanked can retire a pending ticket. Use the existing classifier, codec, gain, 60 ms batching and 1.2 s pre-roll. The decision must arrive after the ticket opens and strictly before 400 ms elapse. This covers a 350 ms gap in the previous clean clip evidence. On expiry resume the exact next sample. Reject stale epochs and tickets. Queue capacity 240 frames. Hold admission reserves 20 frames. No assumption of infinite buffering.

## Frozen offline requirements

Use all 13 cases in the previous hashed manifest. Reconstruct the original synthetic microphone and reference with the project generator. Clean asks and competing speech start at 2 s with silent reference as in the early screen. Score after calibration including its exit. No labels enter the detector. Replay new output 3 s after each committed cut as a mock next answer. Capture stays open throughout. Archived waveforms are open-loop and do not respond to simulated pauses.

* Every intended injection needs exactly one local stop in [0,300) ms and an independently confirmed cut for that ticket before expiry. Require both interruptions in each paired fixture. Report virtual stop and cut times separately. No allowance for network or speaker drain in this screen.
* No extra pauses, cuts or speech releases on any case, including echo, noise and the unintended background voice. A reversible false pause still fails.
* Preserve captured input sequence and pre-roll at cuts. Verify ordered playback on rejection across all 481 sample boundaries, stale decisions, expiry, repeated holds, and capacity. Require uninterrupted microphone ticks and zero refusals during qualification cases.
* Run existing rendered-count and live-count-replay checks including the interrupted checkpoint, two questions, continuation to 50 and suppression of 51. These establish deterministic reconstruction only.
* Any missing evidence, error or failure means no device qualification. If eligible, require the same implementation on the physical badge, actual onset-to-silence below 300 ms, zero false pauses, repeat interruptions, two answers and correct count continuation using local playback. Simulation alone never qualifies hardware.
