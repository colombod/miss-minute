# Historical Miss Minute release evidence for mm-duy

For the latest staged builds, results and remaining release gate see the [December 19 delivery report](../docs/delivery.md). The runs below are tied to the listed earlier revisions.

**Hold release. The listener heard no answer after interrupting.** The December 19 Wi-Fi dialogue passed on 95fd6fa with the one-shot test overlay. Two attributable local stops are still unverified. Keep the existing production routing and firmware. Do not repeat the paid dialogue to measure stops.

## Latest supervised pilot · December 19 · FAIL after successful interruption

One authorized conversation on 674c661, no retry. Original app, settings, protected ranges and badge volume 100 verified. Mac muted at 50%, access revoked and both production aliases unchanged. The listener interrupted successfully and heard nothing afterward. Answer delivery failed and continuation was not demonstrated. No valid user speech-end to answer timing was obtained.

The relay logged an interruption at 15:38:28.921 UTC, replacement ready at 15:38:29.980, recognition at 15:38:31.295 and the first audio delta at 15:38:31.372. That 2.451 s interval begins at the relay decision and ends at incoming model audio, which can include silence. It cannot establish playback. The host rejected a second low edge at sample index 1429 after 29.485 s and sent stop. The later idle closure was downstream. A low edge alone cannot distinguish an unintended interruption from muting during a pause. The original host discarded its evidence before analysis.

The [offline regression](replay/test_pilot.py) reproduced the premature abort. The updated host continues through 2,000 frames with an extra mute or cut, flags the run for review, suppresses ambiguous timing and still rejects transport loss. The archived dialogue PTY passed separately. This changes measurement only. The next product question is whether the replacement audio was voiced, delivered and selected by the badge before mute. Do not request another live trial just to test the host fix.

The [closed-loop regression](../scripts/check_handoff.mjs) runs under `sh scripts/check_gateway.sh`. With a synthetic provider, injected vote and stubbed physical codec, the relay and C++ badge gateway passed all 12 nonquiet frames of a short replacement reply in order after the old reply was blocked. The silence-only control logged first audio but no nonquiet offer. With receipts suppressed, the offer appeared without a write confirmation. Lab logs now match the first confirmed nonquiet frame to its reply and one-based sequence without logging contents. A write proves neither audible sound nor correct words. The test compiles the firmware playback loop, forces an unowned mute in the gap and checks that a short second write earns no receipt. The host writes a separate playback.json summary before transcription, even on partial capture. It records selection and subsequent reference activity independently. The simulated serial run matched the archived reference at 18.88 s. A partial summary cannot pass the pilot. The archived deployment predates the relay logs. The failed run lacks these records and remains unresolved. Judge recovery by hearing the answer and continuation, independent of any stop timing target.

## Earlier supervised single-badge pilot · December 19 · FAIL, ended early

One paid session on 3c89f2c, no retry. Paired check passed and GPT Live reported ready. The host received 553 consecutive 20 ms samples (11.06 s) and rejected a 21-byte status 12.295 s after capture setup, before the planned 40 s stop. The relay counted 393 input frames and logged an idle timeout after 6.587 s of inactivity, then close 1006. No first recognition was logged. These counters measure different points in the pipeline.

The status length fits an early firmware FDSCOPE footer, but the tag and subsequent LINK counters were not retained. The reason for the early end remains unknown. No valid answer, continuation, interruption, false-stop or speech-end timing score is available. The host now preserves validated early terminal counters before rejecting an incomplete run. The older scripted dialogue result below is separate.

**Transport evidence.** The host marker was at 15:10:42.814 UTC. The 12.295 s host interval puts rejection near 15:10:55.109, with the rollback receipt copied by 15:10:55.147. Relay logs put readiness at 15:10:45.378, last ingress near 15:10:52.852 (idle observation minus 6.587 s) and idle close at 15:10:59.439. Host and relay clocks were not synchronized for latency measurement. The later idle observation cannot identify the original failure.

The sealed meter sends SAMPLE after local submission. The relay increments count by three on message ingress before processing. Thus 393 represents 131 inbound batches. The 160-frame difference cannot establish loss or queue depth. Backlog requires offered minus the smaller of returned and playback cursor to reach 240. Neither returned nor cursor survived. The host retained the count only. A 21-byte FDSCOPE line fits the firmware finish sequence, but its identity is unconfirmed.

**Offline regression.** Run `python3 -B qualification/replay/check_early.py` with NumPy and pyserial. The pilot entry point matches the installed host source. Synthetic 553-frame runs reproduced the host discarding a plausible footer. The updated reader sends stop immediately, reads at most 13 ordered lines within one second and the existing deadline, checks the boot and counters, and rejects every early exit. Invalid or incomplete evidence stays unverified. Injected ReadFailed and returned=390 are test values only. If the problem recurs in an independently authorized session, inspect firstFailure, offered, returned, loss and scope before attributing cause. A zero failure code does not establish a healthy link.

Rollback verified both app receipts, original firmware, settings, protected ranges and badge volume 100. Mac settings matched at 50% muted. Temporary access revoked and both production aliases verified unchanged.

Use the already exercised 95fd6fa overlay on the protected GPT Live deployment with one real person. At the microphone-open cue, say “Count from one to ten, one number per second.” While she speaks after five, say “Stop. What is two plus two?” After “four,” say “Resume counting.” No touch or computer operation.

Pass this scenario when the user can interrupt once, hears four, and hears the next number after the last audible one through ten without a spontaneous cutoff or repeated prompt. Compare the listener’s account to the speaker transcript, one mute and cut, and continuity counters. Review discrepancies. The [pilot](replay/pilot_call.py) reports estimated question-end to first answer drive separately using [offline word alignment](replay/pilot_words.py). Leave unclear timing unknown. Neither 300 ms nor a particular answer delay decides this pilot.

The [generated entry point](replay/pilot.py) passed a PTY run using prior speaker audio, synthetic question and simulated counters. It recognized four and the continuation at seven after six, matched first drive at 18.88 s, and rejected an injected second mute. This is host validation only. A successful pilot establishes one supervised scenario and does not qualify unrestricted deployment.

## Evidence by requirement

The gate comes from the requested two-question run and the [voice and setup instructions](../README.md). Status applies to the evidence named in each row. The test build disabled paid retries, external actions and persistence. It used the real badge and Wi-Fi with USB measurement and scripted sound.

| Requirement and source | Status | Evidence and limits |
|---|---|---|
| Signed workspace and direct Wi-Fi to Vercel, [setup](../docs/prototype.md) | PASS | Unpaired 401 and paired WebSocket 101. Badge verified the protected endpoint. [Workspace isolation tests](../backend/test/turn.test.mjs). |
| Continuous microphone and zero self-interruptions, requested dialogue | PASS | 104.8 s, 5,236 mic frames, zero all-zero frames, zero reported losses and gaps. Exactly two intended cuts. No general noise or all-volume claim. |
| Correct answers and resume through 50, requested dialogue | PASS | Offline speaker transcription confirmed 1–6, four, 7–12, seven, 13–50. No missing or repeated count. [Checkpoint regressions](../backend/test/staged.test.mjs). |
| Recovery after a false vote, requested at 44 | PASS | [Simulator evidence](../contracts/evidence/recover-wifi.json) and [suffix replay tests](../backend/test/reply-scope.test.mjs). No false vote in this live run. |
| Local attenuation strictly under 300 ms twice, engineering hypothesis | INCONCLUSIVE | TX commands at +297.625 and +235.625 ms. Speaker drive already quiet 10 and 180 ms earlier. Neither command establishes a forced stop. The old 100 ms lookback also admitted two earlier natural endings. |
| End of user speech to first correct answer audio | INCONCLUSIVE | Badge mic onset to first electrical answer drive about 4.98 and 5.72 s, including prompt speech. Resume requests to numbers 7 and 13 took about 4.18 and 4.07 s. No agreed end-to-end limit. |
| Rollback and restricted staging, requested safeguards | PASS | Original app read back, protected ranges unchanged, settings matched, badge volume 100, Mac muted at 50%, access revoked and both aliases unchanged. Production never moved. |
| Local face rendering, saved profile parsing, provisioning and tap handling, [user guide](../README.md) | PASS | [Face rendering](../scripts/test_face.cpp), [profile parser](../scripts/test_profiles.cpp), [tap handling](../backend/test/reply-scope.test.mjs) and provisioning tests passed locally. |
| Physical swipe, phone setup, edit/forget, touch and untethered battery operation on this candidate | NOT TESTED | USB instrumentation bypassed the normal hold. No new hotspot or battery requirement. |
| Conversation history, tasks, preference review and pending replies, [voice guide](../docs/live.md) and user requests | PASS | [History](../backend/test/turn.test.mjs), [task, approval and FIFO reload](../backend/test/release.test.mjs) tests passed locally. Earlier user observation confirmed two queued replies in order. |
| Cloud memory after restart, scheduled learning and offline notification playback on this revision | NOT TESTED | The measurement session did not exercise private Blob, scheduled reflection or wake delivery. |
| Wrath routing, read-only status and confirmation only for outbound work, [handoff](../docs/constellation.md) | PASS | [Routing and claim tests](../backend/test/wrath.test.mjs), [status follow-up](../backend/test/live.test.mjs), Go authorization and simulated worker tests passed. Earlier production smoke evidence is historical. |
| Spoken badge → private Tailscale → Wrath → badge on this revision | NOT TESTED | No external agent in the arithmetic run. Dispatch, queue wait, execution, result return and spoken delivery are separate unmeasured intervals. |

**Regression checks — PASS.** Run `LEAN=/absolute/path/to/lean sh qualification/check.sh` with Lean 4.36, Node 26, backend dependencies and C++17. [Synthetic relay events](../backend/test/staged.test.mjs) cover resuming at 12 after delayed, partial and duplicate receipts for 6–11, clarification on a permanent hole, failure after four seconds without recognition, continued mic delivery and unsent frames forwarded once. The [gateway mock](../scripts/test_gateway.cpp) checks first failure ordering and the nonterminal repeat prompt. These checks cannot identify the original disconnect cause.

**Timing interpretation.** Within the same relay request, confirmed cut to replacement readiness took 865 and 810 ms. Cut to first recognized transcript took 2.490 and 2.372 s. First accepted audio deltas followed recognition by 68 and 30 ms and could contain silence. Resume checkpoint to generated number took 1.432 and 1.161 s. First mic/control ingress and provider commit were not timestamped. No synchronized RTT, transport split or percentile can be derived. The relay closed 1006 after 7.027 s of inactivity following successful badge completion.

## Independent decisions

- **Local stop comparison.** Under 300 ms is plausible and unproven. The sealed meter’s duplex worker applies mute locally on the TX path with 10 ms observations. The live commands left just 2.375 and 64.375 ms to reach 300 ms. The first leaves less than a single measurement bin. The 96 ms VAD setting supplies no guarantee for the complete detector and codec path. Compare two forced stops during matched continuing playback using the [scorer](replay/score.py). Both conservative upper bounds must be below 300 ms for that comparison. Electrical reference is a proxy for audible output. Two observations cannot establish reliability, a human preference or a product SLA.
- **False stops.** Require zero unrequested playback cuts on complete speaker-only controls and the scripted dialogue. Reject data loss, extra mutes and missed or repeated content even if the answer eventually recovers. The live scenario passed. Missing physical controls remain inconclusive. An empty capture cannot pass.
- **Answer timing.** Use the last near-end speech sample to the first audible content of a correct answer on one clock. The [archive check](replay/check_timing.py) estimates 3.014 and 3.761 s from aligned prompt file ends to the first driven 10 ms bins. Clip boundaries can include silence and first drive can precede intelligible speech. No verified speech endpoints or agreed maximum exist. The 800 ms confirmation window measures neither audible silence nor the agent wait. Tool dispatch, wait, execution, return and speech need separate observations when exercised.

**Recommendation.** Keep correctness, mic continuity, uninterrupted speaker-only playback, successful interruption and recovery, and verified restoration as functional gates. Keep broad hands-free qualification open pending complete physical controls. Do not block a supervised dialogue pilot solely on the provisional 300 ms comparison. Neither release nor other product routes are certified here.

## December 19 protected replay attempt

**FAIL in the host harness before playback.** The first preview lacked the TypeScript authentication module at runtime. The JavaScript preview passed unpaired 401 and paired 101 after the access link propagated. The sealed meter installed and verified once. Preparing prompt 2 raised `NameError: Path` before the player, badge stage handshake or PONCE start. No start marker, no prompt, no measurement and no second physical attempt. Both local stop bounds and the self-stop count for this replay are **NOT TESTED**. The earlier live dialogue pass stands.

**PASS for restoration.** Both app receipts matched their write intents and the protected prefix matched the original. The final device check confirmed the original release, boot data, settings, OTA and tail. Badge volume returned to 100 and Mac output to muted at 50%. Temporary access was revoked and both production aliases remained unchanged. No paid calls.

**PASS offline after repair.** The generated entry point reproduced the missing import. Pre-install now encodes both prompts. The regression checks both WAV payloads against the sealed PCM, then exercises the capture entry point with simulated I/O. Six scoring tests, transport and cleanup simulations and eight negative controls passed. A new physical attempt requires separate authorization.

## December 19 corrected one-shot replay

**Harness FAIL. Local stops and self-interruption INCONCLUSIVE.** On `aeb2ee65` the real prompt preparation verified 47,128 and 46,908 mono samples at 24 kHz. Preview `dpl_6zyse2g9sjcpVtPdYZLaMKSewsKB` matched the sealed provider-free bundle. Host checks returned 401 and 101. The badge passed its protected Wi-Fi check and the host sent one boot-bound start. The serial reader rejected a line as unexpected and attempted stop. The original line was discarded. Request logs establish the badge check upgrade only.

The rollback receipt copy followed the start marker by 0.967 s on the same host filesystem, before the first scheduled control at 3 s. This interval measures host file events only. No qualifying controls, prompts, electrical bounds or false-stop count. No retry or paid model call.

**Rollback PASS.** Both app receipts matched their intents and saved prefixes. Final readback verified release, settings, boot, OTA and tail. Badge volume 100, Mac muted at 50%, access revoked and both production aliases unchanged.

**Offline only.** A synthetic ESP informational line reproduced the parser exception. The host now tolerates up to eight informational or empty lines before sample one, reports rejection category, length and sample count without retaining private data, and rejects resets, malformed headers, overflow and midstream noise. The real rejected line remains unidentified. No classifier, relay or firmware tuning.

## Offline startup finding after the corrected run

The exact discarded line cannot be reconstructed. The sealed meter uses USB Serial/JTAG for console and measurement. In main.cpp, PONCE opens the gateway then initializes the duplex front end before SAMPLE 1. Normal ESP logging is disabled. The linked VAD model creation code references printf directly and the image contains its model banner. Nine instances across three older physical logs establish a plausible source. The [PTY test](replay/check_pty.py) reproduced rejection with those archived bytes on 8b07e24 (161 bytes, zero samples). This establishes parser incompatibility only.

**PASS offline.** The generated host accepted this exact banner once before sampling. The PTY carried the actual setup commands, split header and binary records, a real-time first control, accelerated subsequent samples, stop, archived trailer order and final boot check. Injected resets before and after start, lost sequence and control mute all failed closed. Prompt playback and badge measurements were simulated. No physical verdict changed.

## Physical comparison procedure, subject to separate authorization

1. **PASS offline only.** The [sealed host checks](replay/README.md) exercise one-shot success, stall, EOF, wrong boot, serial and playback errors, timeout restoration and independent cleanup. Require a separately authorized, protected replay endpoint with no provider credentials or fallback. Verify pinned binaries, badge identity and current rollback, both production aliases, initial settings and volumes. Require check-only 401 without pairing and 101 with pairing, plus the badge check handshake.
2. Run the identical two uninterrupted controls first. Require all 450 receipts per clip and matched electrical drive. Only then allow one prompt per matched passage. Abort on missing control, uncertainty, timeout or extra cut. Request stop at 51 seconds with a 60-second hard limit. No repeated windows.
3. Require both independently scored bounds below 300 ms, zero false stops, continuous mic and no lost playback. On any outcome revoke access, restore and read back the exact original app, verify protected ranges, saved settings, volumes and both aliases. A passing replay supports only the local comparison for those two probes. No promotion is implied.
