# Release evidence • 14 December 2026

The baseline included a synthetic Live interruption, a local preference test and a separate silent badge round trip. It did not establish the combined experience. All observations here use the Miss Minute checkout based on `634151f`. The release artifacts are identified by their deployment IDs.

## What the proof covers

[Minute.lean](Minute.lean) contains 17 theorems, a successful handoff example and a wildcard grant counterexample checked by Lean 4.36.0 with warnings treated as errors. No custom axiom or omitted proof is used. [check.sh](check.sh) checks the source, regenerates the 64 confirmation outcomes, compares them with [allow.txt](allow.txt), then runs the backend suite against that relation. The runtime checks feed the actual [authorization function](../backend/lib/guard.mjs) all combinations of verified input source, explicit confirmation, readback, same revision, freshness and route availability.

| Property | Implementation evidence | Limit |
| --- | --- | --- |
| Principal and stream separation | Authenticator checks signature, age, action and exact session. Cross-session stream requests with the wrong scope returned 401 twice. | The gateway and issuer must protect their shared key. The proof assumes unforgeable, correctly scoped grants. |
| Read after successful save and noninterference | A random preference saved on one eve deployment was recalled on a later one. Another workspace returned unknown. | The logical map models a completed write. No guarantee about model recall on every utterance, concurrent profile edits, data deletion or retention. |
| Turn supersession | Code checks a generation before reporting a tool result. Tests inject a late result after speech, tap and close. A tap replaces the upstream connection and drops the stale stream. | No proof about buffered sound already played, recognizer timing, room noise or accuracy of natural-language interpretation. |
| Draft and custody | Tests replace the draft, expire it, interrupt readback, race two worker claims, cancel and finish. The Go test checks a valid dispatch signature, bad keys and stale time. | Requires atomic versioned writes and a trusted worker. A worker may fail after claim. The contract does not promise exactly-once execution. |

## Failures that changed the implementation

- Session-level access needed a second check beyond profile scoping. On the first deployment, a different synthetic identity could open a stream by ID. The gateway now mints a create grant and a separate stream grant only for the session it receives. The public agent never accepts a raw badge credential.
- One spoken readback omitted the leading word “to” in “to reply”. Confirmation failed closed. The parser now normalizes this introduction before storing and reading back the same content.
- A startup burst caused an upstream audio rejection. The gateway paces the backlog. A dropped connection never replays the prior request.
- A first gateway release returned 500 on the WebSocket endpoint. The previous alias was restored and rechecked. A TypeScript import from plain JavaScript and incomplete tracing of eve dependencies were corrected by injecting the typed route and bundling the client at install. The protected preview returned 426 on HTTP without a WebSocket upgrade.

## Deployments

The eve service wrote a test preference on `dpl_D9x3Ymqkv1Pjhc1sd2BLD8LaUSLy` and recovered it on `dpl_5KVwahNetedsCmYFAuKvn1htAyFy`. Only the latter contains the stream authorization fix. Do not roll back to the first agent deployment.

The gateway test deployment `dpl_6Gu6biWiQ1gEDUB7N6hYZqHDchgv` passed the synthetic spoken correction, profile save, profile recall and Wrath draft. The initial tap test exposed new speech from history on the replacement socket. The fix waits for fresh input and omits that history after a tap.

The production gateway `dpl_BUEcz9B4xMEt4tvUkSi6nevgbcY2` uses GPT-Live by default. Synthetic 24 kHz input over authenticated WSS returned 620 of 620 frames on spoken correction, 600 of 600 on tap and 1,000 of 1,000 on recall. Independent transcription of the gateway output captured “one two three pineapple”, “One, two.” and the saved blue orchid preference respectively. The last voiced frame of the tap test occurred at 5.50 seconds. The tap was sent at 5.60 seconds and no further voice arrived before the 12-second test ended. This does not measure tap latency during continuous sound. The actual USB-bound 11101 badge reported paired and connected and exchanged 100 silent Wi-Fi frames with that deployment. No firmware or Wi-Fi changes were required.

No physical microphone, off-site hotspot, speaker or echo acceptance is implied by these results. The real Wrath mailbox initially reported an uncertain outcome. The home worker was active, but the prior Vercel tunnel log showed a missing tag. An isolated registration using the local key confirmed Tailscale rejected the requested tag. No existing job was retried.

## Network scope and deployment

The Tailscale admin console showed a universal source and destination grant. Adding a narrow grant on top would still allow every destination. The approved replacement preserves unrestricted traffic for direct member devices and limits the bridge to TCP 18443 on the intended server. All 14 listed machines were member-owned at inspection. Lean checks the proposed source classes and port rule in isolation. Actual policy authorization, device classification and access tests are separate operational checks. The saved policy was reloaded and checked after approval. Its TCP test permits port 18443 and rejects ports 22 and 443 on the server. Its UDP test rejects 18443.

On the production gateway the worker credential received HTTP 401 on voice upgrade and on the turn endpoint. A synthetic badge credential received 401 on both worker and tunnel endpoints. The three Python worker tests and the Go tunnel test passed. The source and deployment tests have different coverage. A successful role check says nothing about whether an authorized connection can reach the home worker.

The replacement key registered a temporary client with only the Miss Minute tag. It connected to the pinned amplifier-srv-01 worker on TCP 18443. This check sent no agent request. The worker service reported active. The gateway was redeployed with the updated production secret as `dpl_FLyYjs4Gz3zB6sgRhb2bTfHzkH4S`.

## Authorized Wrath acceptance

The first synthetic speech session stopped with an incomplete draft missing “ready”. The checker withheld confirmation and cancelled that unsent draft. On a fresh session the checker read back the exact stored draft before sending one confirmation. The production worker recorded verified delivery at 15:10:57 UTC, and an independent authenticated mailbox read returned `done` with “clock ready”. No dispatch was repeated. This used synthetic audio over the public gateway with the actual badge workspace. The handoff recording returned 1,497 of 1,525 expected frames before the test client closed. The transport assertion failed, so the checker now waits up to five seconds for outstanding frames while retaining the exact count assertion.

A fresh voice session asking for agent status returned all 900 frames. An independent transcription included “clock ready” but rendered the recipient name as “Router”. Physical pronunciation and clarity need a listener check.

## C9 · 0.6.1 physical comparison

The original 0.6.0 silent check completed three 100-frame streams on boot
`e5ca1413` in 2.779, 2.749 and 2.724 s including connection setup.
After the app-only 0.6.1 install, readback matched and protected ranges
were unchanged. The production gateway was
`dpl_5CkRoydigbnMnWX1ULcKted74FHv`. The new firmware was
`314a5b372c344b2f75b8d76f875b13fffc5baa3619580384049b63c117b24f52`.

All three DAC runs below used device 11101, boot `1cebc7c1` before and
after. Each input contained 700 frames. See [the benchmark](https://github.com/colombod/miss-minute/blob/ab9193da23dbb94b930c55b67dbe29ba6d77032a/docs/live.md)
for how to reproduce. The run order was fixed count, adaptive count,
adaptive interruption. The model generates different speech on each run
and network conditions vary. This is a sample, not a latency guarantee.

| Physical path | Elapsed ms | Worst write interval ms | Intervals over 30 ms | First audio ms | p95 / max frame delay ms | Mean speech age ms | Starved ticks |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| Fixed count | 14368 | 212 | 7 | 3965 | unmeasured | fixed lead 320 | unmeasured |
| Adaptive count | 13982 | 21 | 0 | 4202 | 400 / 510 | 337 | 10 in one event |
| Adaptive interruption | 13982 | 21 | 0 | 3803 | 110 / 312 | 130 | 0 |

The fixed and adaptive counts both transcribed from one through seven.
The second synthetic clip began at 5.4 s during the interruption run.
The digital speaker output transcribed as “One, two, stopped. Pineapple.”
The last counting sound ended near 6.18 s on that trace. The DAC path was
active but the microphone was disabled. The timing is not a measurement
of acoustic interruption latency. Two earlier independent Mac simulations
returned “apple” and “one” instead of pineapple. Only the badge run used
actual playout timing for the echo reference. Tool access and memory were
disabled on these synthetic runs.

## C10 · Live interruption timing

Firmware 0.6.2 app `07b57d824c853237773d6593688b43b8401c50c2cbe17eea49d189f739aba22a`
passed readback. Protected ranges matched. The one-call real microphone
test stayed on boot `47539039` and ran 1,250 frames in 24,999 ms. The
wearer reported self-interruption before speaking. No valid user stop
latency can be inferred. The echo peak was 25.3 ms after the speaker
frame, with 0.06% microphone clipping and zero speaker underruns.
No audio from this test was saved locally.

Production gateway `dpl_2WLSzwyXH2vbJf2hqdZVNLDFjRxu` then adjusted
echo timing, speaker peak levels and filtering. The local synthetic room
matrix passed at three gains with no echo-only frames above the test
threshold and detectable foreground audio at all nine mixed offsets.
Detection of some overlapping words took up to 820 ms in that simulation.
The remote synthetic feedback run returned 1,100 frames, one simulated
underrun, and responded with pineapple and four in the same session.

The post-change physical speaker benchmark on boot `827121cb` returned
the same answers without a new press. It ran 1,100 ticks in 21,979 ms,
worst interval 21 ms, 3 starvation events totaling 13 ticks, p95 network
delay 180 ms, max 321 ms. The synthetic correction started at 7.8 s in
a pause. Another number played until 8.78 s. This does not measure a real
overlap. The microphone was off for that synthetic test. Real-room
acceptance remains unverified after the server change.

## C11 · Wrath work inquiries

The read-only query suite exercises 16 forms across seven handoff states,
including a draft. The deployed authenticated routing check returned the
paired workspace’s verified reply with no change to the handoff record.
No message was dispatched. The final deployed voice check on a disposable
workspace with an expired draft reported the missing update without asking
to send another message. The transcription rendered the spoken name as
“Morath”. This check covers the paired handoff, not other Wrath sessions.

Two further acoustic test windows expired without a physical start.
Neither yielded a normal-volume latency measurement.

## C10 · Repeat on 0.6.2

Physical boot d308e59c, 1,250 frames in 24,999 ms, 21 ms worst write
interval. The acoustic reference lag was 25.6 ms. The wearer reported
continued counting over their correction. Near speech appeared around
12.06–12.20 s and the count-like sequence continued to 15.27 s. A further
speaker interval occurred at 15.87–16.45 s. Without retaining audio we
cannot identify its content. A queued-output cut at 8.62 s preceded the
correction. The second cut arrived at 15.72 s. Frame RTT p95 was 770 ms,
max 1,061 ms. The live mic remained open. No verified follow-up response.

## C10 · Speech-driven cut on the actual badge

On boot 63055ae0 the 25-second real-mic diagnostic completed all 1,250
frames. The wearer confirmed pineapple, four and then resumed counting.
The initial speaker interval was 6.332–9.892 s including the measured
32.2 ms acoustic lag. No cut occurred before the correction. Independent
mic onset was likely 9.340 s with stronger sustained sound from 9.660 s.
Filtered speech began at 9.720 s. The first cut was at 9.880 s.
Estimated stop delay was about 0.55 s from likely onset, or 0.23 s from
sustained speech. This is a single call, with uncertainty due to echo.
One buffer starvation tick, no clipping. Network p95 was 190 ms versus
770 ms on the earlier call. The resumed count started at 21.072 s and
was still audible at the diagnostic time limit. Reaching fifty remains
untested. No local recording was retained.

### C12 · Adaptive speech gate, 2026-12-14

The Lean rule checks short runs, confirmed onset and suppression during
a pause. It assumes correct classifier decisions. The Node tests cover
pre-roll, separated spikes, pure ringing, reset during inference, rearming
and loading the packaged model. All 33 backend tests passed.

On synthetic echo replay with the lab count, knocks, clicks, rustling,
a broadband burst and fan noise each passed zero frames before the spoken
clip. Onset occurred 340 ms from the start of the clip. At half level
it took 340–360 ms. At quarter level two runs exceeded 1.5 s.

The first live gateway replay cut on a knock at 5460 ms. After adding
the ringing check, the deployed lab WebSocket returned 1100/1100 frames
with one cut at 8140 ms for speech injected at 7800 ms. Transcription
included pineapple and four. The simulation also reported 69 underrun
ticks. These measurements do not measure acoustic latency on the badge.

### C13 · Offline candidate, 14 December 2026

The original 0.6.2 Wi-Fi benchmark failed at 389 ticks, with 289 returns,
six gaps, 111 missing playback ticks and zero cuts. The earlier gateway
deployment dpl_79LKkvi8HkAvBJGCnC5gTXjKk92k completed before the research
candidate. Firmware 0.6.2 remains installed. The [candidate](https://github.com/colombod/miss-minute/blob/ab9193da23dbb94b930c55b67dbe29ba6d77032a/docs/voice-loop.md)
adds device recovery, playback receipts and a common calibration profile
locally. No production or device acceptance is implied.

Run `LEAN=/path/to/lean sh contracts/check-voice.sh` with the local
synthetic fixtures and the ESP-IDF image. The Lean model checks logical
transitions. C++ checks retry eligibility, deadlines, buffering and
codec parity with JavaScript. Mock provider events exercise quiet input,
two interruptions, a follow-up and missing receipt handling. Synthetic
room replay varies six noises, two voice levels and both codecs.
It tests the echo and speech path separately from mock turn events.
No external job or live microphone is needed. The remaining release gate
is integrated physical acceptance, including actual radio loss, both
questions, correct count continuity and late job delivery.

### C13 · Integrated validation, 14 December 2026

The 0.6.3 app verified against both original backups and the 0.6.2 receipt.
It failed the extended Wi-Fi fixture after 22.063 s with 100 outstanding
frames and one cut. The lab forbids automatic recovery. The 0.6.4 build
groups three 244-byte blocks, uses 23040-byte TCP windows and caps outstanding
audio at 240 frames. Each upgrade passed app readback and protected-region
checks. The matching 0.6.4 receipt is upgrade-429a8a115fa0-verified.json
under the private backup directory. Production gateway deployment
dpl_8AzcVaE8ksN2WBtzY7T4xUkK9WpV supports ima3, ima1 and the PCM path.

| Check | Observation | Scope |
| --- | --- | --- |
| Contract suite | Lean, 42 Node tests, TypeScript, codec parity, playout and backoff checks passed | Offline |
| Speaker interference | 24 noise replays passed. The separate offset sweep detected 24 of 24 phrases with zero cuts on 12 echo-only controls. Two took 980 ms, failing its 800 ms target | Recorded synthetic clips |
| Link fault injection | Full ring, two disconnects, exhaustion, abandonment and idle exit passed against the actual Gateway class with stubbed TLS and RTOS | Host execution, no real radio outage |
| Work custody | Queued and claimed work survived simulated cuts and read-only follow-ups without writes | No external assignment |
| Gateway lab | 4650 frames, cuts 480 and 240 ms from injection, p95 384 ms and maximum 1324 ms. Resumed at six and ten. Slow speech reached 44 at the fixture deadline | Synthetic client |
| Physical badge | Same boot 3d195a9f, 4650 ticks in 92981 ms, no tick over 30 ms, worst 21 ms. First voiced output 6342 ms. 4614 replies measured by exit. p95 at least 1 s, maximum 2335 ms, average voiced age 699 ms | DAC only |
| Physical continuity | 29 gaps, 489 missing 20 ms ticks. Three cuts at 12500, 33620 and 42400 ms. First two were 1700 and 1220 ms after injection. The last request asked for two numbers per second | Fails clean playback and fast interruption |

The physical trace transcript included “got it” where pineapple was requested,
then four, a resume at six, another four and a count through fifty.
The primary transcription skipped eleven. An independent transcription
disagreed around the break and produced extra numbers past the clip, so
exact continuation cannot be certified. The controlled fixture closed
without a WebSocket close handshake at its fixed deadline. Neither the
hardware clock nor a transcript establishes what was heard in the room.

### C13 · Speech boundaries and packet bursts, 14 December 2026

The 0.6.5 installation matched upgrade-bf5a5bc78cce-verified.json by full
application readback. Protected ranges were unchanged. The production
gateway is dpl_9QTnNQ2NkqZnEkLbf3gWCVkRgwuo in fra1. The local suite
passed both Lean checks, 44 Node tests, TypeScript, the gateway fault
harness, 24 noise replays, codec parity and the ESP-IDF build.

Replaying the 0.6.4 output against three ordered delay schedules at eight
phase offsets each gave these results. The sums span eight replays per
row. The simulation assumes the link eventually delivers within capacity.

| Schedule | Gaps before | Gaps after | Mean voiced age before / after, ms |
| --- | ---: | ---: | ---: |
| Healthy | 0 | 0 | 160 / 180 |
| Moderate | 98 | 0 | 572 / 945 |
| Severe | 133 | 0 | 1712 / 1896 |

With the amplifier muted and microphone closed, boot 3ffbdebc failed
after 2433 ticks in 48638 ms. The longest clock interval was 22 ms.
The badge saw 2193 replies, maximum completed round trip 3543 ms,
two gaps and 67 missing ticks. The outstanding 240 frames filled the
ring. The gateway logged 2361 frames and close code 1006. Only one cut
was observed. This fixture cannot reconnect or return incomplete audio.
A normal call has two repair attempts. Neither path can play a reply
that has not reached the device. Increasing the ring alone would permit
more than 4.8 seconds of unaddressed delay.

In a paired comparison on 0.6.5 the badge stopped at 34539 ms on boot
8836bb38. The gateway logged all 1728 frames. Only 1488 replies were
processed on the device. Longest completed round trip was 3669 ms.
The Mac client's concurrent lab connection received 4650 frames, p95
432 ms and maximum 1370 ms. It injected simulated echo, unlike the
badge. Its transcription ended with “Sure, pausing” and a third cut
at 42360 ms fell within the final resume request. This narrows the
failure to a return backlog on the badge connection. It cannot isolate
radio loss, hosting, TLS scheduling or transport retransmissions.

### C13 · Playback and receive path, 14 December 2026

The 0.6.6 candidate passed Lean, 46 backend tests, TypeScript, 24 noise
replays, all delay schedules, the C++ fault harness and ESP-IDF build.
All eight three-frame speech masks were tested in both languages.
The preview dpl_CoqMNaotMFbyAC41vYQ9mJdGgJZ4 required a WebSocket
upgrade as expected. A GET cannot verify a call.

Production deployment dpl_35timSrxpVgwHfc8nTxtoAR71ZZE in fra1 and
upgrade-31ff7bc70887-verified.json were verified. The app matched by
readback and all protected ranges matched. No network or token changes.

| Measurement | 0.6.6 result |
| --- | --- |
| Synthetic comparison client with simulated echo | 4650 replies, 488220 payload bytes instead of 1134600, p95 260 ms, worst 1692 ms, 121 waits at its fixed playout delay. Both cuts arrived within 800 ms. Transcript resumed at six and eleven through fifty. |
| Badge, amplifier muted and microphone closed | Boot 4da2a49f before and after. 4650 ticks in 92979 ms, maximum interval 20 ms. Gateway saw 4650 frames and close code 1006 at fixture exit. Badge measured 4641 replies by exit. Final RSSI −81 dBm. |
| Return path | p95 190 ms, maximum 523 ms, average voiced age 367 ms. Three gaps and 31 missing ticks, or 620 ms. First voiced frame at 6079 ms. |
| Cuts on the badge | None during injected impacts. 11360 and 33260 ms, respectively 560 and 860 ms after clip starts. Second exceeds the 800 ms lab target. These are control times, not acoustic stop measurements. |
| Intended speaker content | Full transcript counted to five, then pineapple, four, six through thirteen, four, fourteen through fifty. Segmented transcription heard twelve and then fourteen. The last voiced fragment before the second cut lasted only 80 ms. Exact continuity fails acceptance. |

The offline replay in backend/test/rendered-count.mjs uses the saved
device output with an idealized transcript and immediate feedback. It
estimates six and thirteen. This cannot establish the checkpoint sent
during the live run, what the provider generated on that instruction,
or what a person would have heard. The next verification needs separate
observations of the last complete word, checkpoint, and first resumed
word. No physical room, microphone latency, radio outage or actual
Wrath dispatch was exercised by this fixture.

### C13 · Pending microphone frames and late playback receipts

The revised gateway passed 49 Node tests, the Lean and C++ suites,
TypeScript, 24 noise replays and the saved trace replay. The firmware
rebuilt with the installed SHA-256, so no additional flash was needed.
New cases include a seventh voiced frame reported after the cut, an
intervening answer, and unsent correction frames released exactly once.

The fresh-filter sweep still had two 980 ms detections among 24 phrases,
with zero false cuts on 12 echo-only controls. A lower echo threshold that
passed those recordings gave false cuts on other paths and was rejected.
The expanded continuous replay kept the existing filter. Nine speech
offsets were selected during voiced regions of the 0.6.6 badge capture
for each of four synthetic impulse responses. There were no echo-only
cuts and no missed phrases. Seven of 36 first detections exceeded 800 ms
and the worst took 1000 ms. Other onsets within a clip are reported by
the harness. These are isolated detector results before network delay.

The 49-test version ran on dpl_3KmtsNLiEr5TX7pEhqhScrgqjRPN. Boot
9961c16c remained unchanged over 4650 ticks in 92979 ms. Return p95
was 200 ms, maximum 548 ms, RSSI −87 dBm and there were four gaps
totaling 780 ms. Cuts arrived 1180 and 480 ms after clip starts.
The full transcript reached fifty. The second segmented pass heard ten
then twelve, with only 80 ms of audio at the cut. The badge log had
no numeric checkpoints, so this run cannot establish exact resumption.

In the same deployment, the synthetic echo client had numeric checkpoints
five and ten, both matching the first generated number. It failed the
noise check with a cut received at 10244 ms before speech at 10800 ms.
This is a separate failure from the interrupted count. Replaying the
captured echo locally reproduced a false onset at 10120 ms both with
and without injected impacts. Three successive model scores reached
0.87, 0.90 and 0.91 even though the echo processor was returning zeros.

### C13 · Muted echo and resumption

Model state still advances on silence. Completely muted inference windows
now break the onset run. The same saved trace produced no cut with or
without the impacts. The added test with a mock classifier failed before
the change and passed afterward. Lean checks the signal predicate. The
full suite passed 51 backend tests, both saved-trace tests, 24 noise cases,
C++ checks, TypeScript and the firmware build. Two timing tool tests also
passed. The two slow fresh-filter cases remain. In the four-path replay
all 36 phrases were detected, eight after 800 ms, with no echo-only cuts.
The replay keeps playing the synthetic far end even after a cut and
cannot prove real-world accuracy.

Production dpl_2ce2nGQLVM89u5BE3PvF2p1c8MUN had matching hashes for
all 30 deployed JS and TypeScript source files. The sparse client received
4650 frames and spoke through fifty, with checkpoints six and eleven.
It failed the interruption budget with a 1051 ms first cut. The badge
stayed on boot 93fa431e. Its cuts were 400 and 660 ms from clip starts,
and its checkpoints five and ten matched both model and playback.
There was one 120 ms gap, p95 120 ms and peak 552 ms. The badge
transcript stopped at forty-six at the 93-second fixture deadline.

The extended diagnostic uses the same injection schedule and allows
27 more seconds to finish. The separate long microphone capture uses
two 625-frame rings. Lean checks the bounds and separation. The C++
harness checks retained frames for early, late and closely spaced cuts,
wraparound and silence. Three Python timing tests passed, including
ordering disjoint segments. This does not measure a real microphone.

### C13 · Extended device run

Boot ca8cc667 on 0.6.7 ran 6000 frames over 119981 ms, with a worst
interval of 21 ms. It ended with the same boot ID. The two cuts came
480 and 360 ms after injection. The overall transcript included both
answers and reached fifty. Only 120 ms of speech preceded the second
cut in the final voiced region. Both cut estimates were unavailable.
Six gaps cost 1520 ms of playback. The return p95 was 230 ms, maximum
1167 ms, and final RSSI −88 dBm.

A compiled-code audit found that 0.6.7 loaded the playout counter even
when no diagnostic was active. During a normal reconnection the repair
task owns that counter. Firmware 0.6.8 gates the read on a diagnostic
buffer, a valid gateway and absence of recovery. The 0.6.7 and 0.6.8
app readbacks passed, including unchanged protected flash. Receipts
upgrade-124a48ee291b-verified.json and upgrade-ea88f3b97ed1-verified.json
are kept beside the two private backup copies.

A gateway fallback can recognize a number sequence when input recognition
misses a counting request. A lone number or two numbers cannot enable the
fallback. As before, only offered frames with speaker receipts advance
the estimate. The updated 52-test suite, TypeScript, Lean and the two
recorded regressions passed. The filter timing limitations above remain.

### C13 · Installed 0.6.8 and production gateway

The Vercel production alias pointed to dpl_CGeXTuiHDpCYYnHsX8c7HYdaxGK7.
The 30 deployed JavaScript and TypeScript source hashes matched the
workspace. Firmware app SHA-256 was
ea88f3b97ed160ac3b7f8445f2c8ca9bc022530472ebf776ee4d0136202157c2.

| Observation | Result |
| --- | --- |
| Physical badge over Wi-Fi | Boot c72a9407 before and after. 6000 frames over 119979 ms. Longest clock tick 21 ms. Server processed 6000 frames and logged 1006 at fixture exit. |
| First request and impacts | First voiced frame 5220 ms. No cut during injected impacts. |
| First correction and follow-up | Count through five, pineapple, four. Server cut estimate six, resume checkpoint six, generated six. |
| Second correction and resume | Six through ten, four, eleven through fifty. Server cut estimate eleven, resume checkpoint eleven, generated eleven. |
| Independent checks | Both the full transcript and seven separately transcribed segments agreed on the words, both resume boundaries and fifty. Final voiced region ended at 87360 ms. |
| Link | RSSI −85 dBm at exit, 5994 replies measured by exit, p95 230 ms, maximum 983 ms. Average voiced age 501 ms. Four gaps totaling 51 ticks or 1020 ms. |
| Timing | Cut flags 11280 and 32900 ms, 480 and 500 ms after clip starts. Prior voiced regions ended at 10440 and 32280 ms, before those injections. Both occurred during pauses. No acoustic stop latency can be inferred. |

This completes the scheduled synthetic sequence. It cannot certify
a human interrupting audible speech. The muted badge had no acoustic
feedback, active microphone or real background job. Hold release acceptance
for an actual wearer, including continuous audible speech, ordinary noise
and a follow-up, and for live connection recovery. The host checks cover
bounded retry and job custody separately. No live assignment was made.

## 15 December 2026 · C14 duplex investigation

See the [hardware comparison and design](https://github.com/colombod/miss-minute/blob/ab9193da23dbb94b930c55b67dbe29ba6d77032a/docs/duplex.md). Lean 4.36.0 checked Duplex, Loop and Minute with warnings treated as errors. Generated admission vectors matched the checked-in fixtures. Replayed callbacks reproduced the old provider becoming eligible again. The corrected path retires it before shutdown. A two-interruption test verifies the correction samples arrive once in order and the next question uses the replacement stream. A duplicate receipt cannot extend the echo tail.

Firmware 0.7.3 on one boot ran 11 ten-second synthetic inputs. Across 11,000 ten-millisecond capture blocks, all arrived, with zero TX queue overflow, receipt loss or AFE underrun. Peak measured feed and fetch time per block ranged from 27.4 to 27.8 ms across runs. Queueing absorbed these peaks in this sample. The local session replay on those traces cut 12 of 12 times, 260–460 ms after clip insertion, with zero cuts on the five negative controls. Inputs reused a small set of synthetic clips, with variations in gain, echo delay, room response and noise.

The authenticated production check on deployment `dpl_Eyr5cxUuUBRi8A4ZDhYncjURohM6` via the Mac returned 664 of 664 three-frame batches. Four intended cuts occurred 400 and 260 ms after insertion across two double-talk cases. Noise and delayed echo produced none. Per-run p95 round trip was 56–64 ms. This measures the Mac path. On the badge, three simple silence checks each reached 100 frames. In one failed full-load replay Vercel processed 255 frames, but the badge observed only 15 before hitting its 240-frame backlog. Peak server batch time was 4 ms. That run failed despite zero RX queue loss. These are separate acceptance boundaries.

The 0.7.4 comparison moved Wi-Fi allocations off preferred PSRAM. A replay at −86 dBm on channel 1 still failed, with 36 replies for 276 frames. Vercel processed all 276 and emitted one cut. The badge received none of the cuts. Across 761 read polls no timeout was followed by positive socket availability in the diagnostic. This does not exclude losses between the edge and client. The changed allocation alone is insufficient. The DuplexRing proofs and C++ harness cover both observed backlog boundaries and the converse case of stalled playback with an up-to-date return cursor.

0.7.5 scans all channels for the saved SSID and sorts matching APs by signal, retaining the authentication floor and saved profile order. It adds a silent FDWIRE control that sends the same three-frame protocol to the same simulated provider, independent of the front end. The paired FDLINK run adds ESP-SR and scheduled playback, with both transducers simulated. The main release check, including the Docker build, passed with 59 Node tests. The additional ring proofs and C++ cases passed separately. The app-only installer verified SHA-256 `77977819bf74125d94bc7d6d440294e770298ed9884cbf741652b4ffc178347a` by comparison with the candidate and checked all ranges outside the write against their pre-write digests.

| 0.7.5 boot 4d10e767 | RSSI, channel | Replies by tick 500 | p95 frame age | Local attenuation from insertion | Cut received from insertion |
|---|---|---:|---:|---|---|
| Transport only | unmeasured | 495 | 100 ms | n/a | n/a |
| Double talk | −70 dBm, 6 | 495 | 160 ms | 400, 240 ms | 520, 400 ms |
| Impacts and echo | −69 dBm, 6 | 495 | 170 ms | none | none |
| Delayed echo | −68 dBm, 6 | 495 | 170 ms | none | none |
| Softer double talk | −69 dBm, 6 | 495 | 170 ms | 400, 240 ms | 640, 420 ms |

The check runs exactly 500 ticks. It sends full batches of three, so 498 frames are eligible. The final in-flight batch is not drained. The protocol is a series of short independent sessions. Local attenuation denotes the decision to lower gain, and cut denotes processing of the server fence. Neither marks acoustic silence. Age is rounded up to 10 ms and capped at 1000 ms. Server logs use the connection-close code 1006 when the diagnostic tears down the socket without a WebSocket close handshake.

Boot e4eafc1b of the same 0.7.5 app selected channel 1, −86 to −89 dBm. All eight replays failed before tick 500 with 0–69 returns, including a repeat of the same double-talk input. Each reported zero internal queue loss. This association-dependent failure rules out treating the successful boot as evidence of reliable reconnection. Signal, AP, channel and interference varied together. We cannot assign the entire effect to RSSI or infer a universal threshold from these data.

Firmware 0.7.6 was installed after the full contract and build check. SHA-256 `6938e94c003e96fbd5d41de47fef19a7107d30d20390e533fb9014743f2dedb4`. App readback matched and the protected ranges compared equal before and after the write. RadioChoice models one-association preference and weak-candidate fallback. The proof assumes a working driver and successful configuration updates. The hardware check records signal and channel without storing radio identifiers.

| 0.7.6 boot | Input | Signal on channel 6 | Replies by tick 500 | p95 age | Local decision | Received cut |
|---|---|---|---:|---:|---|---|
| 1a8988c0 | Double talk | −69 dBm | 495 | 170 ms | 400, 240 ms | 520, 400 ms |
| 1a8988c0 | Impacts and echo | −70 dBm | 495 | 160 ms | none | none |
| 9690d9ea | Softer double talk | −69 dBm | 492 | 170 ms | 400, 240 ms | 580, 400 ms |
| 9690d9ea | Delayed echo | −70 dBm | 495 | 170 ms | none | none |

Each boot ID stayed fixed within its pair. The two boots both chose the stronger radio. All 4,000 scheduled capture blocks arrived. No playback queue overflow, receipt loss or AFE underrun occurred. All four expected cut controls arrived. Neither negative control caused attenuation or a cut. This sample establishes the synthetic conversation path over Wi-Fi across one restart. The acoustic feedback loop, user speech, audible stop time, long-form counting with a real model and live handoff were not exercised in this investigation. No real voice provider or external agent was invoked by the replay.

### Acoustic bench preparation

On 15 December, the separate USB-only image compiled and the regular image excluded its ROOM command. Installation stopped before any flash write when the identity-matched USB endpoint did not return data, including after a native bootloader handshake. No physical recording or speaker test ran. The Mac output was muted. The initial badge app remains the last verified installation, with no new successful boot observation.

With saved DSP traces and virtual time, the 300-second repeated echo scenario ran 15,000 ticks with 14,997 voiced outputs and zero cuts. Twenty interruptions within a single simulated session yielded 19 detections on the current rule. At 32 seconds the classifier peaked near 0.84 and missed the 0.85 threshold. The offline candidate additionally accepts six consecutive non-tonal windows at 0.75 or above while retaining local agreement. It detected 20 of 20, with 260–520 ms to the server decision. Five negative controls and the echo soak produced no cuts. These reused clips informed the rule and are not held-out validation. The 300 ms goal is unproven. No deployment, external voice requests or handoffs were made in this comparison.

### Physical speaker and microphone comparison, 15 December 2026

After physical reconnection the application returned a fresh boot ID. Both temporary diagnostic app installs passed prior-image checks, byte-for-byte readback and protected-region comparison. The first 12-second real-speaker run on boot 8b708520 showed one false gain reduction at 1020 ms and no cut. A second instrumented app counted near-rail samples (absolute value at least 32760) on every ADC channel of interest. All four 12-second trials ran on boot d8d08587 with the same prerecorded speech, volume 80, physical DAC, two physical microphones, hardware reference, ESP-SR and local check provider. Neither the Mac speaker nor a real model supplied speech in these trials.

| Profile | MIC1/2 gain | MIC3 gain | MIC1 / MIC2 near-rail samples | Reference peak | Local gain reductions | Remote cuts |
|---|---:|---:|---:|---:|---|---:|
| 0, prior default | 30 dB | 0 dB | 316 / 283 | 190 | 1020 ms | 0 |
| 2, reference only | 30 dB | 24 dB | 321 / 285 | 2577 | none | 0 |
| 1, microphones only | 24 dB | 0 dB | 0 / 0 | 189 | 1020 ms | 0 |
| 3, combined | 24 dB | 24 dB | 0 / 0 | 2577 | none | 0 |

All four cases had zero reference clipping, queue losses or AFE gaps. Lower microphone gain prevented clipping on this clip. Higher reference gain prevented the repeatable false attenuation in both paired comparisons. The baseline did not exhibit a hard cancellation. This does not establish a cause for every earlier reported cancellation. Coverage is limited to this unit, speaker setting and room. Gain changes can affect quiet speech detection and headroom at other volumes.

The five-minute combined-gain physical echo test on boot 18d6d598 completed all 15,000 ticks with 14,988 voiced frames. No full cancellation, near-rail sample, RX or TX loss, missing receipt or AFE underrun occurred. One temporary attenuation started at 236.12 seconds, so the strict no-attenuation control failed. No separate near-end stimulus was scheduled. The cause of this single event was not independently identified. This was an extended local diagnostic with a repeated speech source. Normal conversation duration policy and remote streaming were not exercised.

### Independent near-end and injected speech

All runs used the temporary physical instrument at profile 3, badge volume 80, local provider and the original production voice detector. The Mac speakers were unmuted by the wearer. System output reported 100%. The host scaled only the generated files. Absolute sound pressure, distance and wearer voice were not calibrated.

Boot e2cec979 used a 0.15 digital multiplier. The acoustic noise case had one brief volume reduction and no cuts. All three noise alignments were below the confidence floor. The 111-second speech session completed 5,550 ticks, with 17 cuts and 25 local attenuation events across 20 scheduled interruptions. Twelve microphone samples reached the near-rail threshold. The initial correlation search permitted invalid starts before the playback command. Excluding those and weak matches left 12 confirmed overlaps with median cut time 501 ms. Eleven yielded a reference drop at or after local attenuation, median 396 ms. Only three of the scheduled trials met the 300 ms target. The runner now searches only from the playback command onward and rejects reference drops before attenuation. Earlier broad-window timing summaries should not be used.

Boot ae76c509 added clips at the ADC boundary to the real speaker and microphone loop. Three synthetic 2-second noise sequences caused three false cuts. The interference contained a modulated tone with clicks and impacts, at roughly 1050 digital counts RMS. The 8 speech insertions used two alternating clips with RMS 364 and 320 counts over the two-second slots. Seven cuts occurred, six inside the 1200 ms timing window. The other cut occurred exactly 1200 ms after injection. This run used the earlier reference timing logic. A reference dip prior to the local decision cannot count as a verified response. Neither injected condition measures human acoustic sensitivity.

Boot 5d3ee596 used multiplier 0.25, the same speech clips, and the corrected timing bounds. The 19.2-second external noise segment had two attenuation events and zero cuts. Its alignment scores (6.7, 6.1 and 6.1) failed the 10.0 floor. This is inconclusive, not a noise pass. The subsequent 111-second speech segment had no reboot, clip, capture loss, receipt loss, queue overflow or AFE underrun. All twenty externally played clips had verified overlap. Twenty cuts occurred and voice activity was present in every window. The first cut at 4560 ms occurred 1361 ms after the estimated 3199 ms onset, outside the 1200 ms match window. Thus the preset test matched 19/20. Only four reached low speaker reference within 300 ms.

| Interval from correlated onset, all 20 scheduled trials | Median | p95 | Range |
|---|---:|---:|---:|
| First local attenuation decision | 367 ms | 577 ms | 163–798 ms |
| Speaker reference below 16% for at least 100 ms | 429 ms | 635 ms | 205–818 ms |
| Confirmed cut control | 459 ms | 902 ms | 263–1361 ms |

These descriptive statistics include the late first event. Each stimulus had exactly one cut before the next stimulus. The host's strict matched-subset median reference time was 425 ms and median cut time was 457 ms. Timing grid sizes were 10 ms for reference and 20 ms for software controls. An attenuation can recover before cancellation. These results measure the real badge and local simulator at the tested level. They do not measure last audible sound in the room, semantic correctness of follow-ups, or Wi-Fi and live provider latency. The preset acoustic acceptance failed. No paid model calls were made. Only aggregate measurements and event times were retained.

The equipment comparison supports the 24 dB microphone and 24 dB reference gain pair for the tested volume. The soft speech and noise results preclude claiming an overall latency or sensitivity fix. The trial sustained classifier remains off. The next design issue is how to recognize near-end speech early while discounting tonal interference. The local decision alone already exceeds the 300 ms target at the median.

### Return to regular Wi-Fi firmware

0.7.7 SHA-256 `2b12e723fcbdcaf7eed5512d144cefd984588b5b82d035a13eaec034c253c81c` was installed with readback and matching protected regions. Its image lacks the ROOM command. Post-install boot fa641186 passed FDWIRE with 495 returns and 110 ms p95. Two synthetic corrections cut at 540 and 420 ms. A subsequent noise replay unexpectedly cut at tick 98 with local VAD active and no attenuation decision. This case is distinct from the injected tone which did cause local attenuation. The returned event trace did not record individual receipt ages.

The server test reproduced a mechanism consistent with that trace. When a single playback receipt was missing, local VAD alone could supply the local vote while speech was still pending. The revised quiet-tail rule requires delivery of all pending full-gain speaker blocks before using local VAD without attenuation. An uncredited block therefore keeps the stricter rule until the overlap expires. This can delay the first follow-up in a damaged stream. Ordinary listening outside the overlap still bypasses the gate. The regression test failed before the change and passed afterward, along with a positive case for completed delivery, Lean TailEvidence and 62 Node tests. Nine acoustic measurement tests also passed.

Production deployment `dpl_6exxipyiSGMvyxLS3wdbbQMzrdJ4` reached READY on the public alias. Compared with the previous deployment, only lib/live.mjs changed across 38 source files. The experimental classifier was excluded. All six authenticated synthetic Wi-Fi tests on 0.7.7 boot 64f7ea4b passed, with no reset or internal queue loss. Three repeats of the failing noise input and one delayed echo input yielded zero cuts or attenuation. Normal and softer speech yielded four expected cuts at 600, 400, 560 and 400 ms. These are control receipt times on the badge. They still exceed the 300 ms target. The tests used the simulated provider and closed transducers. No post-deployment acoustic or live-provider acceptance is implied.

### Gate A · 0.7.8

[Qualification report and evidence](https://github.com/colombod/miss-minute/blob/ab9193da23dbb94b930c55b67dbe29ba6d77032a/docs/gate-a.md) for the three consecutive full-duplex hardware trials on 15 December 2026.

The regular 0.7.8 app matched flash readback and all protected ranges were unchanged. Boot 9456d8e4 returned MMA1 NET 1 1 1 on the third poll and retained volume 80 and the same boot ID. This confirms configuration, Wi-Fi and clock readiness, and gateway selection. No provider session was opened. The two binaries, source snapshot, hashes and measurements are frozen locally in `.private/frozen-gate-a-0.7.8/`.

### Gate B · 0.7.9

[Local qualification and evidence](https://github.com/colombod/miss-minute/blob/ab9193da23dbb94b930c55b67dbe29ba6d77032a/docs/gate-b.md) dated 15 December 2026. All 20 external fixture interruptions reached low speaker reference within 300 ms, with 20 cancellation receipts and no rebound. The measured noise control and fresh three-boot Gate A regression passed. The report retains the earlier unexplained volume-80 failure. Both offline replays verified against the frozen lab binary. The regular image passed byte-for-byte flash readback with protected ranges unchanged. Boot 8e246282 returned MMA1 NET 1 1 1 on poll 13 with volume 80 and stable identity. No paid conversation was opened.

### Gate C · 0.7.10

[Local qualification and evidence](https://github.com/colombod/miss-minute/blob/ab9193da23dbb94b930c55b67dbe29ba6d77032a/docs/gate-c.md) dated 15 December 2026. Two consecutive seven-prompt conversations resumed after 7 and 14, completed 50, and accepted the last follow-up. No disturbance in the 60-clip challenge lowered gain or cancelled playback. Fresh A and B records and both C sessions passed replay against one instrumented binary. An earlier two-block input loss remains a rejected record. Verified restoration of the regular app on boot 27e94f5c. No paid inference or deployment.

## Gate D · 15 December 2026

[Wireless acceptance record](https://github.com/colombod/miss-minute/blob/ab9193da23dbb94b930c55b67dbe29ba6d77032a/docs/gate-d.md) and [candidate trial index](evidence/gate-d-0.7.11/candidate/runs.json). The diagnostic deployment is separate from the live service. The archived Vercel source and firmware must match the test records. The verifier checks the simulated provider wiring, aggregate acoustic and transport criteria, delivery sequence and an authenticated Wi-Fi battery boot without USB on either network. It runs the A/B/C Lean predicates and the [D model](GateD.lean) against the selected evidence. The replay passed after the user removed the Mobile hotspot requirement. Mobile hotspot remains unverified.

```sh
export LEAN=.private/lean-4.36.0-darwin_aarch64/bin/lean
d=.private/frozen-gate-d-0.7.11
(cd "$d" && shasum -a256 -c SHA256SUMS)
.private/tools/bin/python scripts/replay_gate_d.py contracts/evidence/gate-d-0.7.11/candidate "$d/instrumented.bin" "$d/stage.json"
```

The formal checks assume the measured values. They cannot prove microphone fidelity or Wi-Fi availability. The transient lab key is confined to the private build. The regular binary excludes the lab endpoint, credentials and diagnostic commands.
