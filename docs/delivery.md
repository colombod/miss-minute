# Miss Minute 0.7.13 · December 19, 2026

**Installed on the paired ESP32-S3.** The gateway and Eve are live. Power on the badge, wait for Wi-Fi, hold the face until the listening bars appear, release and speak. Tap while listening to close the microphone. [Installation, configuration and the five-prompt check](installation.md) · [Architecture](architecture.md) · [Usage and rates](costs.md) · [Release evidence](../qualification/results/production.json)

## Delivery and acceptance

| User journey | Result | What was verified |
| --- | --- | --- |
| Interrupt twice and get two spoken answers | Passed on physical Wi-Fi hardware | The Mac spoke the five prompts into the badge microphone. The deployed gateway revision 09ae26b, then on its protected address, used real GPT Live 1.1. The electrical speaker monitor contained “four” and “seven”. The [physical record](../qualification/results/microphone-3.json) shows exactly two local mutes, two cuts and no extra start. |
| Continue at the next number | Passed | The count ran 1–6, 7–12 and 13–50. All 50 words matched independently in order. Only two speech regions fell outside the number bank. Listening and offline transcription confirmed both answers. |
| Keep listening during playback | Passed locally throughout the test | 4,450 consecutive 20 ms frames, no all-zero microphone indicator, maximum frame interval 42 ms and FDLOSS 0/0/0. Of 4,450 offers, 4,449 returned by shutdown after the final word. The 89-second trial admitted 570 microphone frames in five windows. The local detector stayed active between prompts while the test uplink sent silence. |
| Remember a preference across restart | Passed across the hosted deployments | A fresh synthetic principal saved a randomized clock theme on the earlier Eve service. A new session through the new production gateway and Eve returned the exact value without seeing it in the question. [Eight cold processes](../qualification/profile-restart.mjs) also checked replacement, isolation and deletion with a local Blob substitute. No personal preference was changed. |
| Delegate to Wrath and receive a result | Passed through the actual worker | After a binding mismatch failed safely, the previous binding was preserved. A separate verified badge session dispatched a confirmed draft over Tailscale. Wrath claimed it at 5.8 s and returned “clock ready” at 11.1 s. The task was not resent during rollout. |
| Deliver pending results after reconnect | Passed on hardware with an isolated service | [Interrupted playback, offline arrival and ordered delivery after reboot](../qualification/results/inbox-restart.json). A separate hosted test fetched the same queued ID twice before ACK and received 204 after closure. Production rejects malformed and unknown keys and accepts an idempotent ACK replay. |
| One-turn audio | Passed on protected staging | A 1.964 s question produced a 96,000-byte reply, “Two plus two is four.” Realtime Mini and Whisper were metered separately. |
| Standalone startup and pairing | Passed on the normal installed app | The badge joined its saved Wi-Fi and polled the inbox on two boots. A forced restart changed the boot ID. Both boots completed 100 silent authenticated exchanges, each with a stable boot ID and volume 100. USB provided power and test control. The badge used its own network connection. |
| Spend limits and failure handling | Passed | Admission limits, duplicate settlement, conflicts, cached token splits, partial billing, disconnections, stale answers, exact exhaustion and negative ACKs have regression coverage. [The cumulative ledger](../qualification/results/resumed.json) reconciles to the production balance. |
| Recovery | Passed | All three temporary app upgrades returned to the trusted previous image. Both original backup reads matched, release readback matched and the protected ranges were unchanged. The production alias destinations were recorded before and after deployment. |

## Listen to the result

The package includes **speaker-reference.wav**, the unedited 12 kHz speaker drive signal. The input prompts are absent because no raw microphone stream was recorded. Times are approximate and relative to the recording.

| Offset | Speaker output |
| --- | --- |
| 9.08–14.94 s | One through six |
| 19.18 s | Four, answering two plus two |
| 27.45–33.19 s | Seven through twelve |
| 37.70 s | Seven, answering days in a week |
| 45.80–83.40 s | Thirteen through fifty |

To audit the WAV from the extracted source directory, run the following with the dependencies in scripts/requirements.txt.

```sh
.private/tools/bin/python -B qualification/staged/verify_reference.py \
  qualification/results/microphone-3.json ../speaker-reference.wav
```

The weakest best correlation was 0.7387. The strongest competing peak was 0.5132. The check compares a complete recording with all 50 templates and prints the two non-count regions for review. It cannot determine the words of an arbitrary answer. The microphone was real, the speaker asking questions was computer-generated, and the monitor measured output at the codec. The trial does not establish human listening quality, unrestricted room transcription, touch operation or battery endurance. The installed app was tested separately with silent authenticated traffic.

The two local mute commands occurred at 14.65 and 33.03 seconds on the TX clock. The test did not retain an acoustic onset waveform. A sub-300 ms acoustic interruption bound remains unverified and is a separate engineering comparison.

## What changed after failed checks

* [The first microphone trial](../qualification/results/microphone-1.json) produced silence after the first question and an extra mute before eight. Commit 3915aee uses the physical speaker reference to assign a fresh reply ID. The classifier weights and thresholds stayed frozen. Commit 70ead30 adds a [bounded fallback](live.md#silent-replacement-recovery) for recognized factual questions that receive silent audio. The last two trials received both answers natively. Silent fallback and stale-result handling were exercised offline.
* [The second trial](../qualification/results/microphone-2.json) answered both questions and counted correctly but emitted an extra 80 ms prefix. Commit 09ae26b buffers speculative model audio until the complete request selects the speaker. The final run reproduced early model output without leaking that sound.
* A previous [synthetic-input run](../qualification/results/physical-before.json) spoke twenty-nine for thirty-nine. [Clocked speech](paced-counting.md) uses 99 verified words for explicit English pacing requests. This introduces a distinct number voice. Other answers stream from the provider. The earlier [digital test](../qualification/results/hosted-dialogue.json) used simulated receipts.
* The gateway handles metering and pairing for Wi-Fi and the optional USB client. It rejects direct client-secret creation. Inbox narration uses Mini with token accounting. Unknown ACKs now return 409, malformed keys return 400, and repeated terminal ACKs return 204.

## What the notification test proves

The [speaker-only fixture](../qualification/staged/README.md#speaker-only-notification-recovery) used the candidate inbox controller unchanged. The isolated service shared the gateway's credential verification, store and outbox logic. It served two pinned synthetic clips with no model access. After four codec blocks the diagnostic deliberately paused the first clip. The job remained pending. While the app was offline, the service accepted the second job and rejected premature acknowledgement and both duplicate submissions with HTTP 409.

The second boot had a different identifier, joined the saved Wi-Fi and required a fresh test credential in RAM. The codec completed 9,010 then 18,471 samples. The service closed both jobs in that order and the device read returned 204. No network settings changed. This measures codec completion and server acknowledgement. It does not test a human listener, a router outage, or a spoken Wrath request continuing through a reboot. The [firmware regressions](../scripts/test_inbox.cpp) separately cover damaged audio, changed pairing and failed acknowledgements.

## Production and recovery

The [0.7.13 release](https://github.com/colombod/miss-minute/releases/tag/v0.7.13) identifies the installed source at `8993bf78ff65eb07acc0a24d5554657ebe970720` on the delivery line based on `5d46457`. The repository also contains [voice diagrams](voice-interruption.md) and [historical reports](../contracts/evidence/README.md) added for GitHub publication. The release archive preserves the original tested source.

| Component | Released | Previous rollback target |
| --- | --- | --- |
| Gateway | 09ae26b · `dpl_9MvKY64asc4AsntM9PNmSrqVEVEW` | `dpl_CW73DqAjcx3Xfzu58rF4Ry9ZL9rE` |
| Eve | 576d017 · `dpl_FPM8ESKy5CR2qUo1btBb5dvNajx1` | `dpl_CyRxy47BuUHVh8d6AXrXYF6dEn89` |
| ESP-IDF 5.5.4 app | SHA-256 `73f9ef0c224987506a337dbde831597834e4a5a320a639081e4c999f23ad6a77` | `b95be51134ab70d568966fab726da70654dcf713f65eb88b2b09bf1fcc3c2152` |

Both domains per service resolve to their recorded deployments. Eve health returned 200 and anonymous session creation returned 401. The voice socket returned 401 unpaired and 101 paired. Usage returned 401 unpaired and 200 paired. The [release record](../qualification/results/production.json) includes the source tree identities and protected upgrade checks. The verified application range is 0x20000 through 0x23a000 exclusive. Backup files and pairing credentials stay outside the package. Follow the [recovery procedure](installation.md#device-and-rollback) with the matching private receipt.

## Software checks

The release verification runs locked package installation, Eve build, eight cold process checks, 28 Lean files with vector checks, C++ firmware and playback harnesses, TypeScript, 116 gateway tests, five USB client tests, Go and 38 Python device and replay tests. Another 15 Python accounting tests cover two allowance, six gateway admission, three baseline reconciliation and four cumulative reconciliation cases. The [local check script](../qualification/verify-local.sh) and [installation instructions](installation.md) list dependencies and commands.

## OpenAI reconciliation

The original and resumed snapshots total **35 requests across 20 sessions**. Estimated spend is **USD 0.692150672** of 20, leaving **USD 19.307849328 nominally**. The production gateway has **USD 9.358088 available after holds**. The original qualification pool remains fully reserved. Neither figure is a provider invoice. See [pricing, reservations and audit instructions](costs.md).

| Model | Units | Estimated USD |
| --- | --- | ---: |
| GPT Live 1.1 | 816 active seconds on 21 connections | 0.680000000 |
| GPT-6 Luna | 47,116 input including 11,730 cached reads and 35,362 writes, 126 output | 0.009023200 |
| Realtime 2.1 Mini | 218 text and 19 audio input, zero cached, 122 text and 71 audio output | 0.002033600 |
| Realtime Whisper | 1.964 seconds submitted | 0.000556372 |
| Earlier Mini TTS | 2.15 seconds generated, no token details | 0.000537500 |

## Tracking

The completed Beads work covers preflight and host recovery (mm-vn0), metering and inbox voice (mm-hod, mm-hs7, mm-n8z), profile and delegation (mm-7gg), synthetic hosted dialogue (mm-b47), one-turn speech (mm-q85), historical fixtures (mm-cm9), optional USB (mm-i0l), inbox regressions (mm-3ov), ordered counting (mm-vkc), synthetic-input hardware qualification (mm-xxs), packaging (mm-de6), cold profile persistence (mm-rjb), notification replay (mm-tmr) and independent cost reconciliation (mm-opn).

The resumed work covers gateway-only reservations and combined accounting (mm-q9b, mm-27k, mm-eiq), physical microphone qualification (mm-e3c, mm-7ew), answer and playback corrections (mm-fue, mm-49c, mm-z1p), ACK behavior (mm-pig), hosted preference migration (mm-ws9), reversible deployment (mm-f8o) and standalone installation (mm-bv7) under mm-duy. Future engineering work includes a separate acoustic latency measurement, broader counting languages and longer battery testing.
