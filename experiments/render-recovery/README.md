# Portable playback recovery

This is an isolated C++ coordinator for a future firmware integration. It uses a caller-owned ring and separate IDs for stream, output epoch and write. The firmware and deployed protocol have not changed. The host gives it explicit interruption requests. It does not decide when a voice is present.

[Coordinator](recovery.hpp) · [Lean transitions](../../contracts/RenderRecovery.lean) · [Conversation events](../../contracts/evidence/recovery-conversation.json)

## Boundary contract

One task serializes capture, receive, suspicion, decision and write completion. The output worker must copy the claimed prefix before crossing tasks. A hold stops new writes. A successful old completion arriving during a hold still advances the saved offset. Retirement fences it and waits for its completion before another hardware claim. Only a complete 480-sample voiced packet gets a receipt. A partial write retains its unsubmitted suffix. Unknown acceptance or exhausted storage is an explicit fault. The nonce must change on reconnect.

Inspect the ready head before issuing a write during a gap. The first conversation model opened protection only after a voiced write. This incorrectly submitted one 20 ms frame of the abandoned eight. The corrected coordinator lets an active request protect the next due voiced frame before submission. A future adapter must bind the decision to the same ticket and epoch. The local adapter emulates this binding with one ordered pending ticket. The existing network packet does not carry the full ID.

## Offline evidence

* `bash experiments/render-recovery/check.sh` checks Lean, sanitizer builds, partial writes and late acknowledgments in both orders, and Xtensa compilation in a network-disabled container. The implementation uses 80 bytes on host, with a 96-byte static bound on target. The target wrappers compiled to 578 bytes of text.
* The 962 ordering cases covered all 481 possible sample boundaries. Four replacement cycles rejected stale, duplicate and future decisions. In 5,012 frames of continuous traffic, 2,405,760 samples resumed in order. With no gaps for recovery, 11 holds filled the available reserve and 14 further requests were refused. This remains an admission limit.
* The recorded-count test passes IMA receipt ages up to 21 frames to the backend on the next capture tick. The first harness version credited a receipt before offering the corresponding frame and failed. Correct capture ordering gives 7 and 12 as the next numbers, with the endpoint at 99,540 ms on the source timeline.
* `sh experiments/render-recovery/conversation.sh` runs the real local conversation logic with a deterministic, closed-vocabulary provider and simulated badge. The 6,060-tick run covered seven inputs, two socket replacements and delayed audio handoff. The source generated eight and fifteen twice. In each case the first version received zero credit, then every voiced frame of the resumed word was credited once. The reconstructed delivery contained 1 through 50, four replies, and no 51 during counting. The final explicit question about what follows fifty has a separate answer.

The simulated requests substitute for the failed voice detector. The output receipts model submitted samples. No claim is made about hearing, physical DMA drain, Wi-Fi latency or natural language understanding.
