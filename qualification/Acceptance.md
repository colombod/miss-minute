# Miss Minute release gate mm-duy

**NO SHIP for the hands-free qualification claim.** The December 19 Wi-Fi dialogue passed on 95fd6fa with the one-shot test overlay. Two attributable local stops are still unverified. Keep the existing production routing and firmware. Do not repeat the paid dialogue to measure stops.

## Evidence by requirement

The gate comes from the requested two-question run and the [voice and setup instructions](../README.md). Status applies to the evidence named in each row. The test build disabled paid retries, external actions and persistence. It used the real badge and Wi-Fi with USB measurement and scripted sound.

| Requirement and source | Status | Evidence and limits |
|---|---|---|
| Signed workspace and direct Wi-Fi to Vercel, [setup](../docs/prototype.md) | PASS | Unpaired 401 and paired WebSocket 101. Badge verified the protected endpoint. [Workspace isolation tests](../backend/test/turn.test.mjs). |
| Continuous microphone and zero self-interruptions, requested dialogue | PASS | 104.8 s, 5,236 mic frames, zero all-zero frames, zero reported losses and gaps. Exactly two intended cuts. No general noise or all-volume claim. |
| Correct answers and resume through 50, requested dialogue | PASS | Offline speaker transcription confirmed 1–6, four, 7–12, seven, 13–50. No missing or repeated count. [Checkpoint regressions](../backend/test/staged.test.mjs). |
| Recovery after a false vote, requested at 44 | PASS | [Simulator evidence](../contracts/evidence/recover-wifi.json) and [suffix replay tests](../backend/test/reply-scope.test.mjs). No false vote in this live run. |
| Local attenuation strictly under 300 ms twice, existing engineering target | INCONCLUSIVE | TX commands at +297.625 and +235.625 ms. Speaker drive already quiet 10 and 180 ms earlier. Neither command establishes a forced stop. The old 100 ms lookback also admitted two earlier natural endings. |
| End-to-end responsiveness | INCONCLUSIVE | Badge mic onset to first electrical answer drive about 4.98 and 5.72 s, including prompt speech. Resume requests to numbers 7 and 13 took about 4.18 and 4.07 s. No agreed end-to-end limit. |
| Rollback and restricted staging, requested safeguards | PASS | Original app read back, protected ranges unchanged, settings matched, badge volume 100, Mac muted at 50%, access revoked and both aliases unchanged. Production never moved. |
| Local face rendering, saved profile parsing, provisioning and tap handling, [user guide](../README.md) | PASS | [Face rendering](../scripts/test_face.cpp), [profile parser](../scripts/test_profiles.cpp), [tap handling](../backend/test/reply-scope.test.mjs) and provisioning tests passed locally. |
| Physical swipe, phone setup, edit/forget, touch and untethered battery operation on this candidate | NOT TESTED | USB instrumentation bypassed the normal hold. No new hotspot or battery requirement. |
| Conversation history, tasks, preference review and pending replies, [voice guide](../docs/live.md) and user requests | PASS | [History](../backend/test/turn.test.mjs), [task, approval and FIFO reload](../backend/test/release.test.mjs) tests passed locally. Earlier user observation confirmed two queued replies in order. |
| Cloud memory after restart, scheduled learning and offline notification playback on this revision | NOT TESTED | The measurement session did not exercise private Blob, scheduled reflection or wake delivery. |
| Wrath routing, read-only status and confirmation only for outbound work, [handoff](../docs/constellation.md) | PASS | [Routing and claim tests](../backend/test/wrath.test.mjs), [status follow-up](../backend/test/live.test.mjs), Go authorization and simulated worker tests passed. Earlier production smoke evidence is historical. |
| Spoken badge → private Tailscale → Wrath → badge on this revision | NOT TESTED | No external agent in the arithmetic run. Dispatch, queue wait, execution, result return and spoken delivery are separate unmeasured intervals. |

**Regression checks — PASS.** Run `LEAN=/absolute/path/to/lean sh qualification/check.sh` with Lean 4.36, Node 26, backend dependencies and C++17. [Synthetic relay events](../backend/test/staged.test.mjs) cover resuming at 12 after delayed, partial and duplicate receipts for 6–11, clarification on a permanent hole, failure after four seconds without recognition, continued mic delivery and unsent frames forwarded once. The [gateway mock](../scripts/test_gateway.cpp) checks first failure ordering and the nonterminal repeat prompt. These checks cannot identify the original disconnect cause.

**Timing interpretation.** Within the same relay request, confirmed cut to replacement readiness took 865 and 810 ms. Cut to first recognized transcript took 2.490 and 2.372 s. First accepted audio deltas followed recognition by 68 and 30 ms and could contain silence. Resume checkpoint to generated number took 1.432 and 1.161 s. First mic/control ingress and provider commit were not timestamped. No synchronized RTT, transport split or percentile can be derived. The relay closed 1006 after 7.027 s of inactivity following successful badge completion.

**Decision notes.** The 300 ms value applies only to actual local attenuation. The 800 ms confirmation window is separate. Neither defines a product SLA. No threshold for agent duration, new agent routes or population reliability was agreed. The older [failed staging record](../contracts/evidence/staged-live.json) predates the repair. Keep its failure distinct from the December 19 result.

## December 19 protected replay attempt

**FAIL in the host harness before playback.** The first preview lacked the TypeScript authentication module at runtime. The JavaScript preview passed unpaired 401 and paired 101 after the access link propagated. The sealed meter installed and verified once. Preparing prompt 2 raised `NameError: Path` before the player, badge stage handshake or PONCE start. No start marker, no prompt, no measurement and no second physical attempt. Both local stop bounds and the self-stop count for this replay are **NOT TESTED**. The earlier live dialogue pass stands.

**PASS for restoration.** Both app receipts matched their write intents and the protected prefix matched the original. The final device check confirmed the original release, boot data, settings, OTA and tail. Badge volume returned to 100 and Mac output to muted at 50%. Temporary access was revoked and both production aliases remained unchanged. No paid calls.

**PASS offline after repair.** The generated entry point reproduced the missing import. Pre-install now encodes both prompts. The regression checks both WAV payloads against the sealed PCM, then exercises the capture entry point with simulated I/O. Six scoring tests, transport and cleanup simulations and eight negative controls passed. A new physical attempt requires separate authorization.

## December 19 corrected one-shot replay

**Harness FAIL. Local stops and self-interruption INCONCLUSIVE.** On `aeb2ee65` the real prompt preparation verified 47,128 and 46,908 mono samples at 24 kHz. Preview `dpl_6zyse2g9sjcpVtPdYZLaMKSewsKB` matched the sealed provider-free bundle. Host checks returned 401 and 101. The badge passed its protected Wi-Fi check and the host sent one boot-bound start. The serial reader rejected a line as unexpected and attempted stop. The original line was discarded. Request logs establish the badge check upgrade only.

The rollback receipt copy followed the start marker by 0.967 s on the same host filesystem, before the first scheduled control at 3 s. This interval measures host file events only. No qualifying controls, prompts, electrical bounds or false-stop count. No retry or paid model call.

**Rollback PASS.** Both app receipts matched their intents and saved prefixes. Final readback verified release, settings, boot, OTA and tail. Badge volume 100, Mac muted at 50%, access revoked and both production aliases unchanged.

**Offline only.** A synthetic ESP informational line reproduced the parser exception. The host now tolerates up to eight informational or empty lines before sample one, reports rejection category, length and sample count without retaining private data, and rejects resets, malformed headers, overflow and midstream noise. The real rejected line remains unidentified. No classifier, relay or firmware tuning.

## Single remaining measurement

1. **PASS offline only.** The [sealed host checks](replay/README.md) exercise one-shot success, stall, EOF, wrong boot, serial and playback errors, timeout restoration and independent cleanup. Require a separately authorized, protected replay endpoint with no provider credentials or fallback. Verify pinned binaries, badge identity and current rollback, both production aliases, initial settings and volumes. Require check-only 401 without pairing and 101 with pairing, plus the badge check handshake.
2. Run the identical two uninterrupted controls first. Require all 450 receipts per clip and matched electrical drive. Only then allow one prompt per matched passage. Abort on missing control, uncertainty, timeout or extra cut. Request stop at 51 seconds with a 60-second hard limit. No repeated windows.
3. Require both independently scored bounds below 300 ms, zero false stops, continuous mic and no lost playback. On any outcome revoke access, restore and read back the exact original app, verify protected ranges, saved settings, volumes and both aliases. A passing replay qualifies local stops only. No promotion is implied.
