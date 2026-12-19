# Interruptions during playback pauses

The [previous Wi-Fi trial](WifiSimulated.md) recorded an 824 ms first stop and just 20 bytes left on the voice task. It lacked the frame trace needed to distinguish a late classifier vote from loss of playback identity. The two risks are independent.

## Change and boundaries

The coordinator assigns an ID to the next 35 empty 20 ms blocks after a scoped offer, using the existing 700 ms speaker-tail budget. The 36th empty block has no ID. Only a sequenced block can replace the last real offer or receive playback credit. A new reply replaces the owner. Cut and repair invalidate the previous owner. The classifier still processes every frame, and the relay still accepts only one request for a current offer aged 1–254 frames.

This bounds eligibility by coordinated audio blocks. A stopped coordinator is outside that model. A natural end without an explicit end marker can look like a pause for up to 700 ms.

The duplex session and lab telemetry batch now live on the heap. The room diagnostic has its own stack frame. Disassembly of the two simulator images gave the following entry sizes in bytes.

| Voice path | Prior | Candidate |
|---|---:|---:|
| voice | 12,336 | 4,128 |
| duplexCall | 9,120 | 3,024 |
| Duplex::next | 2,080 | 2,080 |
| Combined | 23,536 | 9,232 |

These sums exclude other callees. The runtime checks for this trial require 4,096 bytes of remaining voice stack and 1,024 bytes each on RX, TX and inference. These are engineering margins selected for this run.

## Offline qualification

Both staged images used the digest-verified classifier. Only the simulator build copies existing scores and decisions to a bounded 2,400-row trace in PSRAM. After the workers stop, USB sends that trace with a CRC. Capture and completion timestamps are on the 10 ms microphone clock. The sequence field samples the TX block at the second half of a capture. A nonzero sequence alone cannot establish electrical drive.

Run `python3 scripts/build_scoped.py pause-sim` and `python3 scripts/build_scoped.py pause-wifi` in the provisioned local workspace. Use `sh scripts/check_wifi_scope.sh` and `.private/paired-intent/run scripts/check_scoped.py .private/pause-wifi/pause-wifi` to validate.

- Lean checked PauseScope, WifiScope, TemporalEcho and ResponseScope. The [pause model](PauseScope.lean) covers the budget, retirement, offer age and absence of phantom receipts. These are model proofs. Hardware scheduling and recognition accuracy require measurement.
- Both builds reproduced 34,000 frame decisions from 85 recordings. A second replay masked transport presence in 84 three-frame decision windows while keeping the recorded microphone and reference samples intact. This is a transport perturbation, not fresh acoustic evidence.
- C++ tests covered gaps from 0 to 255 frames, expiry, subsequent replies, duplicate requests and stale offers. Serial tests rejected damaged and truncated traces. Gateway, duplex, TypeScript and 45 relay tests passed.

## Physical Wi-Fi result on 18 December 2026

[Trial evidence with decision windows](evidence/wifi-pauses.json) · [Simulator deployment](https://vercel.com/wintermute-team/miss-minute-gate-d/HAGQ36TNJjdrp3T8PwSJWaRcMEsD)

One 48-second run used the real badge microphone, speaker at 80, Wi-Fi and authenticated simulator. The Mac played prerecorded prompts. The badge connected directly to the simulator. The five prompts matched in order, two cut requests produced two cuts, and the three answers had full voiced-frame credit with matching reference envelopes. No extra cut, reconnect or lost classifier frame was recorded. The worker processed 2,401 frames including shutdown, with the first 2,400 in the CRC-checked trace. No paid provider was used.

| From correlated microphone onset | First | Second |
|---|---:|---:|
| End of frame producing vote | 195.5 ms | 96.875 ms |
| Vote processed | 245.5 ms | 116.875 ms |
| Local codec mute and cancellation request | 255.5 ms | 116.875 ms |
| Relay cut seen by badge | 315.5 ms | 276.875 ms |
| Electrical stop upper bound | Already quiet | 126.875 ms |

The first run of two positive frames ended at 13,080 ms. Scores then fell to 0.743 and 0.115. The next three positives completed at 13,180 ms, during a gap with sequence zero and owner 1. The worker finished 50 ms later and TX muted within the next 10 ms. The previous mapping would have supplied ID zero to the guard on those silent blocks. The old run lacks the trace needed to reconstruct its exact decisions.

Seven had 23 of 23 voiced blocks credited. The cancelled eight had zero. After the answer four, counting resumed at eight with all 16 voiced blocks credited. The second interruption prevented fifteen. The reply seven days and hands-free follow-up green both played. Counting through fifty was outside this fixture.

The minimum remaining stack in bytes was 14,320 for voice, 3,288 for RX, 2,784 for TX and 3,260 for inference. Both local mutes passed the 300 ms goal. The strict two-stop gate remains unqualified because the first electrical reference was already low before mute. The second passed the sustained low-drive rule. Neither measure establishes sound pressure at the listener. No thresholds changed and no repeat was run.

The previous app was restored and verified by flash readback. The badge responded after reboot with its prior saved volume of 100. The tested firmware remains a candidate.
