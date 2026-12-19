# Miss Minute voice loop design and decision record

14 December 2026 · implementation and validation · [release agreement C13](../contracts/README.md)

A person holds the face once, asks a quiet question, interrupts twice, and
continues the same conversation. A question about Wrath reads the current
job. A dropped connection never resends work. A tap while listening or
recovering ends capture. The badge shows a brief reconnecting state while
audio is unavailable. Actual room acceptance remains open.

## Why the first request can fail

On 0.6.2 the codec produces 50 packets per second. The old detector could
replace the first request with silence. Separately, a recorded request on
the actual badge reached 389 ticks, 289 returns and zero cuts. The badge
exited at the 100-slot bound after 7.759 s. This reproduces a link failure
without an interruption. Two recent WebSockets ended with 1006 at 12 and
199 packets. That close code alone cannot identify the cause. The location
of the delay across radio, TCP, hosting and inference is unknown.

## Evidence and decisions

The deep-research run dr-a3dffe52 gathered 54 sources with medium overall
confidence. The private evidence store is under .private/research. The
following decisions also use direct checks against the links below and the
installed SDK. No public source establishes end-to-end performance here.

* [GPT-Live WebSockets](https://developers.openai.com/api/docs/guides/voice-websockets)
  need continuous real-time audio. Keep sending paced PCM including silence.
  [Session events](https://developers.openai.com/api/docs/guides/live-conversations)
  give approximate transcript times. A transcript or commentary receipt
  cannot establish the last word played. Avoid importing Realtime response
  truncation or VAD settings into Live. Use local generations and device
  playback feedback as described by [OpenAI's playback guidance](https://developers.openai.com/api/docs/guides/voice-server-controls).
* [ESP-SR](https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/audio_front_end/README.html)
  supports microphone and render-reference channels. Device AEC is the
  preferred experiment for local, low-delay interruption. First qualify
  resampling, memory, CPU and real render delay on this board. Keep one
  AEC in the candidate, the existing gateway WebRTC processor with the
  actual decoded reference selected by the badge. Stacking suppressors
  risks clipping quiet consonants. No ESP-SR performance claim is made.
* [LiveKit turn tuning](https://docs.livekit.io/agents/logic/turns/tuning/)
  separates interruption intent, minimum duration and false-interruption
  recovery. Our speech detector detects voices, including other people.
  Apply it only to overlap. A candidate alone cannot clear output. The
  classifier does not identify a speaker or recognize a backchannel.
* [ESP-IDF Wi-Fi guidance](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-guides/wifi-driver/wifi-performance-and-power-save.html)
  makes TCP buffers and available RAM relevant. The 0.6.2 and 0.6.3 windows were
  5760 bytes. The 0.6.4 build uses 23040 bytes. Compare independent IMA blocks at 97.6 kb/s per direction
  with PCM at 384.4 kb/s, excluding framing. This cannot cure TCP stalls.
  [Opus](https://datatracker.ietf.org/doc/html/rfc6716) over a media
  transport is the next comparison if the compact path misses targets.
  Measure CPU, delay and loss before changing transport.
* [Vercel WebSockets](https://vercel.com/kb/guide/real-time-chat-websockets)
  have bounded lifetimes. Bind capture to a physical activation, transport
  to a replaceable link and work to a durable workspace. Reconnection
  restores completed context and pending job state, never raw audio.
  [Vercel retry guidance](https://vercel.com/academy/svelte-on-vercel/workflow-error-handling)
  motivates stable job keys. Never retry an uncertain external effect
  without recipient deduplication. Use the existing atomic mailbox claim.
  [Live client delegation](https://developers.openai.com/api/docs/guides/live-delegation)
  keeps tool authority in the gateway. A model suggestion cannot authorize
  sending or implicitly confirm a draft.

## Control flow

1. Capture and playback run on the badge clock. During a link repair keep
   the original deadline, discard input and play silence. No raw catch-up.
2. Keep normal listening open after echo processing. During audible
   playback estimate near-end speech, preserve pre-roll, cut the local
   queue on confirmation and invalidate obsolete speech. A cut does not
   close the call. A new question creates a new turn.
3. Track each flagged output frame until the same socket reports its
   sequence after a successful speaker write. A missing receipt fails
   closed. A codec write is weaker evidence than sound heard. Do not
   infer exact count resumption from a generated transcript. Reliable
   word-level checkpoints need aligned audio or explicitly segmented
   output with per-segment playback receipts.
4. Only current user input can authorize work. Eve can return a result
   asynchronously. Keep accepted Wrath jobs separate from superseded
   lookups. A disconnect preserves pending delivery. Only the matching
   receipt can retire it. A disconnected transport cannot authorize work.
5. The model in [Loop.lean](../contracts/Loop.lean) abstracts each cut,
   repair, stop and work acceptance. It assumes correct event labels.
   It cannot establish real acoustics, speaker identity or cloud reliability.

## Calibration plan

These are candidate starting values and sweep ranges, never vendor promises.
Keep gain and room geometry fixed for each comparison. Measure distributions
by link, firmware and boot ID. Retain counts and times without speech logs.

| Control | Candidate | Sweep or constraint | Evaluate |
|---|---|---|---|
| PCM and frame | 24 kHz mono, 20 ms | Fixed provider format | Clock slip, missed writes |
| AEC delay after previous frame | 5 ms | 0–30 ms with measured reference | Residual echo and near speech attenuation |
| Input gain | 11× | 4–12× | Clipping, first-word recognition |
| Onset and continuation | 0.85 × 3 windows, 0.35 | 0.65–0.95, 2–5 windows | False cuts per minute and missed stops |
| Pre-roll, hold, rearm | 240, 200, 1100 ms | 120–320, 100–350, 300–1200 ms | Leading syllables and repeated corrections |
| Speaker buffer | 100–400 ms, rolling p95 | 5–20 ticks | Underrun duration and actual stop delay |
| Outstanding audio frames | 240 | Below 255 reserved for tap in ima3 | Peak age, queue occupancy and repair count |
| Transport retry | 2 per activation | 1 then 2 s backoff, no replay | Deadline and stop dominance |
| Call and idle limits | 180 s and 60 s | Below 185 s relay and 200 s function limits | Explicit end reason |
| Turn seal, readback quiet | 1750 and 800 ms | 600–2000 and 400–1200 ms | Split utterances and premature authorization |
| Delegation acknowledgement | 800 ms | 400–1500 ms | Speech collisions and time to answer |
| Eve execution | 42 s server | Below inbox function deadline | Pending, uncertain, duplicate and late results |

## Acceptance boundary

Run the offline contract suite as one batch. Before release, qualify one
integrated candidate against a stable baseline in a controlled room with
the real microphone. Test fan, knocks, cough, background talk, soft and
normal questions, two interruptions, resume to fifty, and delayed job
delivery across link loss. Track last audible number, first resumed
number, boot continuity, speech onset to acoustic stop p50/p95, first
reply success, stale output and lost ticks. A target of zero noise cuts,
zero duplicated effects and uninterrupted microphone availability within
the authorized call is a release criterion. Report actual latency before
choosing the operating threshold. No deployment follows from simulation.

## Installed result

Firmware 0.6.8 and the production gateway completed the
[120-second Wi-Fi sequence](../contracts/evidence.md#c13--installed-068-and-production-gateway)
with the microphone closed and speaker muted. The expected answers and
resumptions from five to six and ten to eleven through fifty agreed
across playback checkpoints, model output and segmented audio checks.
Four gaps cost 1.02 seconds. Both scripted corrections began during
pauses between numbers, so audible barge-in latency remains unmeasured.

The [extended diagnostics](live.md#067-extended-diagnostics) support one
deliberately activated long call with limited in-memory timing windows.
Production calls still use the original activation deadline and bounded
link recovery. The actual room and physical link-loss checks remain open.
