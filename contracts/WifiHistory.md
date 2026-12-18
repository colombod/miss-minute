# Miss Minute Wi-Fi interruption qualification

The frozen classifier still proposes a cut. The [firmware screen](../firmware/main/acoustic_history.hpp) can veto that proposal before the playback task sees it. A veto leaves the same reply eligible for a real interruption. The mic stays active throughout. The inference worker owns all history and takes its reference from the electrical signal alongside the microphone samples.

## Offline integration

[Integration results and hashes](evidence/history-integration.json) · [Frozen decision ledger](evidence/acoustic-history.json) · [Lean model](HistoryStream.lean)

Both staged builds matched all 37,003 frame decisions across 90 recordings. This includes the time, owner, novelty and outcome of 151 proposals. The screen rejected 60 proposals, including all 45 in the continuous speaker-only session. There were zero cuts on 44 controls. The 45 proposals are correlated observations from one session.

The integration gate preserves the accepted 73 of 78 timely interruptions. The original perfect recall criterion still fails. One interruption was missed, two were late and two decisions came after the original playback mute. The latter cannot establish performance under continuous playback. The eight competing speech votes also remain. This design does not identify a speaker.

The ESP32-S3 linker reserved 14,520 bytes for history. The pitch search ran once in the replay. A separate [synthetic test](../scripts/test_history.cpp) covers matching pitch, missing reference, impulse, cold start, ownership and the strict novelty boundary. Lean establishes equivalence of the conditional search decision and the full Boolean rule, along with readiness on owner changes. Replay checks numerical behavior on the available data. Neither establishes accuracy in every room.

Build with `python3 scripts/build_scoped.py history-sim` and `python3 scripts/build_scoped.py history-wifi` in the provisioned private workspace. Run `sh scripts/check_history.sh` after staging. The simulation build alone enables task runtime counters and uses the isolated simulator credential. Both use the same weights. The local 48-second simulator recognized five inputs in order, processed two cancellations and returned the follow-up. All 45 backend tests passed.

## Badge qualification

One 48-second Wi-Fi exchange against the isolated simulator is permitted. The two prerecorded prompts must start during active passages with at least 300 ms of speech remaining. Score each stop from microphone onset to sustained electrical speaker silence in 10 ms bins. Require two stops below 300 ms on the intended replies, zero additional cuts, three credited answers including the follow-up, complete telemetry, stack headroom and no dropped frames. A missed playback marker invalidates that interruption. Never move a missed prompt to the next reply.

## Physical result on 18 December 2026

**No-go.** [Single Wi-Fi run](evidence/wifi-history.json) at badge volume 80, Mac speakers 88%. The simulator received five inputs in order 1, 7, 4, 1, 3 instead of 1, 2, 4, 5, 3. It began another passage after the second correction. The follow-up arrived during this unexpected playback, was recognized and received its full credited answer.

| Badge clock in ms | First correction | Second correction |
|---|---:|---:|
| Last onset searched by the host | 13,760 | 35,240 |
| Prompt launch at playback marker | 13,860 | 35,340 |
| Accepted frame | 14,140 | 35,580 |
| Local mute | 14,170 | 35,610 |
| Relay cut observed | 14,260 | 35,660 |

The host searched 11,200 samples at 8 kHz from the nominal prompt times. Both launch markers fell 100 ms beyond this search. The apparent onsets in the raw report predate launch and must be discarded. Neither microphone-to-electrical-stop latency can be recovered from the retained data. The simulator also ranks a fixed window ending 3,540 ms after nominal start. Both clips last about 1,960 ms, leaving only about 80 ms for startup and transport after the delayed launches. This is a plausible contributor to the wrong matches. The session did not retain the raw microphone stream.

The screen vetoed 26 proposals. All three accepted decisions followed external prompt launches. The third mute at 40,890 ms followed the correlated follow-up onset by 191 ms. No cut was confirmed to be self-triggered. The invalid onset evidence for the two corrections prevents certifying zero self-interruptions.

The 2,400-frame trace passed CRC and matched the stored SHA-256. No capture, playback or inference frames were reported lost. Worker runtime was 19.01 s over 48.56 s, about 39% of one core. Mean worker wall time was 9.36 ms across 2,401 processed frames. 36 exceeded 20 ms, peak 248.48 ms. No pitch searches were invoked. Minimum stack headroom was 2,832 bytes. No change to weights, thresholds or test windows was made.

## Phase 2 timed rerun on 18 December 2026

**Passed in one physical Wi-Fi session.** [Run evidence](evidence/wifi-timed.json) · [Host scheduler](../scripts/gate_d.py) · [Offline regression](../scripts/test_flow_schedule.py) · [Independent check](../scripts/check_flow_stops.py)

The host now launches on the same fixed 20 ms capture clock used for recognition. At each scheduled instant it requires a sequence within the intended passage. A missing or unrelated sequence skips the prompt and fails the gate. The original physical overlap, microphone correlation, electrical silence and reply ownership checks remain in force. The detector, full firmware image and deployed simulator were unchanged.

The prior TX trace reproduced the 1,500 ms delay. Offline replay verified both corrected launch times and rejected absent, late or unrelated playback. The simulated exchange with a 76-frame playback age and 240 ms synthetic prompt delay recognized all five inputs. All eight Lean files, both builds' 90-recording replays, host tests and 45 backend tests passed.

| Measurement | First | Second |
|---|---:|---:|
| Launch, ms | 12,360 | 33,840 |
| Microphone onset, ms | 12,563.5 | 34,049.875 |
| Speech remaining, lower bound | 4,030 ms | 4,110 ms |
| Local mute latency | 226.5 ms | 90.125 ms |
| Electrical stop latency, upper bound | 246.5 ms | 100.125 ms |

Both electrical stops passed the 100 ms sustained low-drive requirement. The screen rejected 22 proposals. Exactly two cuts occurred, on replies 1 and 3 after the corresponding prompt onsets. All voiced frames of the three expected answers received playback credit. No audio frames were lost. Worker runtime was 18.98 s over 48.75 s, about 39% of one core. 61 of 2,401 worker calls exceeded 20 ms of wall time, with a 196.84 ms maximum. Minimum measured task stack headroom was 2,832 bytes.

Recheck the retained evidence with `.private/tools/bin/python scripts/check_flow_stops.py timed`. The latency bounds describe electrical speaker drive. The single session used prerecorded acoustic prompts from Mac speakers at 88%, badge volume 80, and the isolated Vercel simulator. It qualifies this test configuration only. No live model or paid service was invoked.
