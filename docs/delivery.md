# Miss Minute delivery report · December 19, 2026

**Release held.** The protected gateway and synthetic-input badge completed the two-interruption conversation. The normal microphone uplink on this revision and a production installation are outstanding. The existing public service and original badge app remain the operational versions.

[Install, configure, run and recover](installation.md) · [Architecture](architecture.md) · [Cost controls](costs.md) · [Qualification records](../qualification/results/)

## What ran

The candidate lives on local branch `codex/miss-minute-delivery`, based on `5d46457`. The unaliased Vercel deployment `dpl_HPnndDLDsCYcyAiEmVdEQWQmqSCK` used gateway revision `e7022cf`. The optional USB client followed in `df0800d` and the firmware inbox test in `03506ed`. The separate Eve project built locally. The live profile checks used its existing hosted service. The new Eve usage ceiling is in source and has not been promoted. The package manifest identifies the exact final documentation and evidence commit.

The normal 0.7.13 image built with ESP-IDF 5.5.4. SHA-256 is `92dbb2abb598c1f6e73270de9353e76eb53fda47bb4228e7caf7d8f009726d6b`. The offline upgrade check validated the original backup and prior image receipt for the range 0x20000 to 0x23a000 exclusive. The badge ran two separate diagnostics for the final dialogue and the reboot test. Neither was a release installation. No classifier weights or thresholds changed.

## Acceptance

| Requirement | Result | Evidence |
| --- | --- | --- |
| Real model conversation | Passed on protected staging | Signed WSS, real GPT Live 1.1. The earlier [digital run](../qualification/results/hosted-dialogue.json) received 5,385 of 5,385 frames with two injected votes and simulated render receipts. |
| Two physical interruptions, correct answers, continuation to 50 | Passed with fixed synthetic uplink | [Final hardware evidence](../qualification/results/physical-after.json). Physical microphone and unmodified local interruption detector, badge speaker and hardware reference, two local mutes, two cuts, no extra cuts. The provider received the five fixed synthetic prompts. |
| Ordinary mic-to-provider recognition, full playback and normal UI | Blocked | Automatic approval review rejected the combined temporary flash, live microphone export to OpenAI and paid request because authorization for that audio payload was missing. No such attempt ran on this revision. The approved alternative cannot establish acoustic transcription, wake gesture or ordinary untethered behavior. |
| Continuous listening and stop timing | Partial | 4,519 frames, no all-zero microphone indicator, zero reported capture or playback losses, longest frame interval 41 ms. At shutdown the network reported 4,519 offered and 4,515 returned. Four offers lacked a return at close, after the last word. Two mute commands at 14.740 and 30.390 seconds on the TX clock. No acoustic onset waveform left the badge. A sub-300 ms acoustic bound remains unmeasured and separate from the functional decision. |
| Saved preferences | Passed across two hosted Eve sessions and local process restarts | A synthetic preference persisted for the same principal across hosted sessions. [Eight fresh processes](../qualification/profile-restart.mjs) verified save, recall, isolation, replacement and removal through the Eve storage adapter with a local Blob substitute. Hosted restart and spoken recall after badge power loss remain unverified. |
| Delegation and completion | Passed via real gateway and worker | A prior binding mismatch stopped dispatch. Preserved that binding and used the separate verified badge session. Wrath accepted the confirmed draft over Tailscale, reported claimed at 5.8 s and returned “clock ready” at 11.1 s. No repeat message sent. No new physical spoken delegation. |
| Offline delivery | Passed on the physical badge with isolated prerecorded clips | [Reboot evidence](../qualification/results/inbox-restart.json). Interrupted playback stayed queued. A second job arrived while the device was in download mode. After Wi-Fi rejoined, both completed in order. Separate paid reads of one queued ID returned 36,000 and 38,400 bytes before acknowledgement and an empty 204 read. |
| One-turn audio | Passed on staging | One isolated 1.964 s question produced a 96,000-byte reply, “Two plus two is four.” Turn count went from zero to one. Realtime Mini and Whisper were recorded separately. |
| Cost control and failures | Passed for covered paths | Admission, conflicts, concurrency, partial results, exact exhaustion, duplicate settlement, late closure, cached token splits and failed acknowledgement tested. See [accounting](costs.md). |
| Build, install and rollback | Candidate built, app-only rollback verified | Identity and protected-region checks preceded temporary installation. The public aliases were held back. The normal candidate was never installed as a release. |

The last rollback restored the prior app with SHA-256 `b95be51134ab70d568966fab726da70654dcf713f65eb88b2b09bf1fcc3c2152`. Readback matched the app, boot, partition table, protected prefix, OTA and tail. The restored app completed 100 authenticated silent exchanges with an unchanged boot ID within that check. The badge returned to volume 100 and the Mac to muted at 50 percent. Temporary deployment access was revoked. Both production aliases remained on `dpl_CW73DqAjcx3Xfzu58rF4Ry9ZL9rE`. Diagnostic installs necessarily rebooted the device.

## What the notification test proves

The [speaker-only fixture](../qualification/staged/README.md#speaker-only-notification-recovery) used the candidate inbox controller unchanged. The isolated service shared the gateway's credential verification, store and outbox logic. It served two pinned synthetic clips with no model access. After four codec blocks the diagnostic deliberately paused the first clip. The job remained pending. While the app was offline, the service accepted the second job and rejected premature acknowledgement and both duplicate submissions with HTTP 409.

The second boot had a different identifier, joined the saved Wi-Fi and required a fresh test credential in RAM. The codec completed 9,010 then 18,471 samples. The service closed both jobs in that order and the device read returned 204. No network settings changed. This measures codec completion and server acknowledgement. It does not test a human listener, a router outage, or a spoken Wrath request continuing through a reboot. The [firmware regressions](../scripts/test_inbox.cpp) separately cover damaged audio, changed pairing and failed acknowledgements.

## Listen to the result

The package's speaker-reference.wav is the complete, unedited 12 kHz electrical speaker reference, with silence preserved. It contains no room recording. The input prompts are therefore absent. The Mac played the same five computer-generated prompts in the room. The diagnostic image could send only pinned, compiled speech or silence plus protocol controls. The microphone influenced the local cut decision. No voice sample from it was sent over USB or the network.

| Approximate file time | Heard |
| --- | --- |
| 8.8–14.7 s | One through six |
| 19.1 s | Four, answering two plus two |
| 27.1–30.3 s | Seven through ten |
| 34.8 s | Seven, answering days in a week |
| 44.3–84.8 s | Eleven through fifty, with thirty-nine at about 72.5 s |

Offline Whisper small transcribed the sequence. Listening confirmed both answers. The [comparison tool](../qualification/staged/compare_numerals.py) searched the complete recording for every number independently. All 50 best matches occurred in order. Correlations ranged from 0.7519 to 0.8525. No second peak outside the matched word exceeded 0.5129. This supplements the transcript. A short non-word sound preceded the first restart. Within uninterrupted sections the observed intervals averaged 1.025 seconds and ranged from 0.64 to 2.46 seconds. The server schedules a word each second. Physical output is not metronomic.

## Why the implementation changed

* Earlier measurements aborted on missing preloaded references, a simulated serial close race and an unreleased test startup lock. The launcher now prepares both references and the player before installation, the simulator waits for the stop acknowledgement and the disposable patch has a startup regression test. A missed readiness check on the final stage occurred before installation. Waiting for the app to settle after ROM inspection and checking the same boot twice allowed the pending test to proceed.
* A previous [hardware run](../qualification/results/physical-before.json) spoke twenty-nine in place of thirty-nine after answering both questions correctly. [Ordered number speech](paced-counting.md) uses 99 locally generated words for explicitly paced English counts. Ordinary conversation remains live. This adds a second voice for numbers and a bounded server asset. It avoids per-word provider calls.
* A direct client secret would bypass the gateway ledger. The [USB client](live.md) now uses the authenticated metered endpoint. Historical binary speech responses lacked token usage, so inbox reads now use Realtime Mini and retain unacknowledged items. Uncertain billing holds remain visible.

## Verification

A fresh source archive passed locked dependency installation, Eve build, 28 Lean files with vector checks, TypeScript, 102 gateway tests, five USB client tests and Go. The final worktree passed the same core checks plus firmware inbox coverage. The extended Python suite passed 38 tests, including simulated install, Wi-Fi, host framing, historical Gate C rejection, pilot and score tests. Three reconciliation tests cover request pricing, inconsistent exports and duplicate keys. Two campaign allowance tests included 16 concurrent attempts for ten available slots. Face rendering passed address and undefined-behavior sanitizers. The profile parser, C++ gateway, TX and 492 fixed uplink frames passed. The isolated host replay separately exercised readiness, failure cleanup, reset, invalid frames and control rejection. These tests are scoped to their fixtures.

## Required before release

The production gate requires an authorized normal microphone run with two correct answers, no spontaneous cutoff, complete count and successful continuation. Keep the existing protected backups and verify the ordinary installation, standalone behavior and service destinations after any authorized promotion. Further paid qualification is outside the present campaign allowance. The older supervised failure and earlier successful pilot remain [historical evidence](../qualification/Acceptance.md).

Independent improvements include reducing playback jitter, measuring acoustic timing with a permitted local method, broadening number language support and exercising the optional USB route with physical speech.

## OpenAI reconciliation

The entire December 19 campaign is estimated at **$0.439936** against $20, leaving **$19.560064 nominally**. This includes earlier work in the same execution window. The final physical session contributed $0.082500 for 13, 16 and 70 active seconds. Run `python3 -B qualification/reconcile.py` from the extracted source tree to recompute 23 request lines across 15 sessions. The [sanitized ledger](../qualification/results/usage.json) records individual request units, session aliases, execution groups, sources, cached reads and writes. Treat this as a rate-based estimate. No provider invoice or account balance was retrieved.

| Model | Measured or estimated units | Estimated USD |
| --- | --- | ---: |
| GPT Live 1.1 | 517 active seconds across 12 connections | 0.43083333 |
| GPT-6 Luna | 29,415 input including 5,864 cached reads and 23,536 writes, 63 output | 0.00597564 |
| GPT Realtime 2.1 Mini | 237 input, zero cached, 193 output, text and audio priced separately | 0.00203360 |
| GPT Realtime Whisper | 1.964 seconds of submitted audio | 0.00055637 |
| Earlier GPT-4o Mini TTS | 2.15 seconds of binary output, no token details | 0.00053750 |

The gateway had **$9.610306 available** after settlement and holds against its $10 cap. The separate $10 qualification pool was fully reserved, with no remaining authority for another paid test under that pool. Holds overlap the same calls, including a failed preflight with no provider start. They are never added to estimated spending. The fixed-input final test used the existing unspent reservation after the first readiness check stopped before installation. The direct profile events were repriced using the current higher write tariff for unknown cache retention. Their original estimates remain in the ledger. [Cost design and rate sources](costs.md) explain the assumptions.

## Tracking and release decision

The completed Beads work covers preflight and host recovery (mm-vn0), metering and inbox voice (mm-hod, mm-hs7, mm-n8z), profile and delegation (mm-7gg), synthetic hosted dialogue (mm-b47), one-turn speech (mm-q85), historical fixtures (mm-cm9), optional USB (mm-i0l), inbox regressions (mm-3ov), ordered counting (mm-vkc), synthetic-input hardware qualification (mm-xxs), packaging (mm-de6), cold profile persistence (mm-rjb), notification replay (mm-tmr) and independent cost reconciliation (mm-opn).

The release gate remains open under mm-duy. Ordinary spoken interruption and resume (mm-7ew) and standalone release installation (mm-bv7) remain blocked. The new stage has no public alias. No push or merge was performed. The original development directory and earlier checkpoint were kept separate.
