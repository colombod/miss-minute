# Miss Minute embedded qualification · closed

One evaluation started at 22:24:02 UTC on December 16, 2026 after the Lean and Xtensa checks. **Offline failed. No hardware run.** The 90-minute budget is closed. No thresholds changed after scoring. No payment, deployment or device access.

[Contract](contract.md) · [Lean model](../../contracts/EmbeddedInterrupt.lean) · [Portable observer](observer.hpp) · [One-shot runner](qualify.py) · [Evidence](../../contracts/evidence/embedded-interrupt.json)

| Observation | Result |
|---|---|
| 12 mandatory cases | 8 passed, 4 failed |
| Intended injections | 12 holds and 12 confirmations, 80–240 ms to hold on the simulated clock |
| False holds | 8 total. One in mixed fan, one echo, three echo with fan, three ringing/noise |
| False cancellations in mandatory cases | 0 |
| Unintended speech, reported separately | 1 pause and cancellation |
| Capture, rejection, count reconstruction | 6,825 frames over 13 sessions, 481 expiry boundaries, simulated checkpoints through 50 with 51 suppressed |

**The intended injections do not establish true overlap.** The original sweep was silent during the first 400 ms after the first injection and had barely started at the second hold. The timing figures above are retained for audit only. An earlier two-stage claim of fast interruption during speech was too strong. A muted speaker, active reply flag or queued samples cannot establish acoustic overlap.

The C++ observer is a fixed-state partitioned adaptive filter and periodicity check. Clang address and undefined-behavior checks passed on generated input. The ESP32-S3 object built with IDF 5.5.4 and Xtensa GCC 14.2.0. State uses 25,696 bytes in the host build, with a compile-time bound of 32 KiB also enforced on Xtensa. Object text is 2,333 bytes. Static frames listed by the compiler sum to 352 bytes excluding runtime helpers and interrupts. Maximum host processing measured 31.583 microseconds. The host clock cannot certify the 20 ms badge deadline. No CPU, heap or speaker timing on installed hardware was inferred. The controller and Silero still ran locally on the host.

Control proofs cover predicates and transition safety assuming truthful evidence, not classification accuracy. The unchanged rejection path restored samples but left 400 ms gaps per false hold. This fails the listening experience. Do not flash this candidate.
