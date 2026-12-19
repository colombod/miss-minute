> Historical snapshot. See the [current handoff](docs/handoff.md) and [acceptance record](qualification/Acceptance.md) before using any deployment or command below.

# Miss Minute · December 18, 2026

This branch reconstructs the qualification milestones after the fact. The commit dates reflect recovery. The base is 634151f. The working directory used for deployment had uncommitted changes.

## Device and relay

The release sources under firmware/main include the actual staged classifier, FIR, temporal guard and history code. The build wrapper enables MINUTE_RESPONSE_SCOPE=1. Use ESP-IDF 5.5.4. The dependency template uses portable component paths. The original signed-in hardware environment, local credentials, build caches, private recordings and raw flash images are excluded. This is a source checkpoint, not a byte-for-byte flash backup. Do not use the generated whole-device flash command on a paired badge.

The backend production files match the source payload of deployment dpl_CW73DqAjcx3Xfzu58rF4Ry9ZL9rE. The deployment payload includes api and lib except tunnel_test.go and generated eve-client.mjs, plus root JSON and Go module files. Build-client generates the Eve bundle during installation. The deployment payload SHA-256 is df509227a04596cd6411717280b20c30940cba35d4a5d7fc7ceba0000f31c987.

## Offline and simulation

[Qualification record](contracts/WifiHistory.md) · [Simulator pass](contracts/evidence/wifi-timed.json) · [Offline parity](contracts/evidence/history-integration.json)

The fixed-clock Wi-Fi test passed with two continuous passages. The detector matched 37,003 frame decisions from 90 recordings. This did not establish the performance of paced live speech. The historical staging and replay scripts require the original private workspace. For review without that workspace, run the Lean files directly and compile scripts/test_history.cpp with C++17 and -Ifirmware/main.

## Production qualification failed

[GPT Live report](contracts/WifiLiveHistory.md) · [Measured failure](contracts/evidence/wifi-live-history.json)

The December 18 deployment answered both questions and resumed at 6 and 12. It cut off at 24 without a prompt. The second local mute took 1,122 ms. The production firmware SHA-256 is f998395cee9a6f003bfde7cb8c93d32ef35c6ce16b6eb637fb08f1dcee69880b. This version is **not qualified** for the hands-free interruption requirement.

The diagnostic delta from the release is in qualification/meter.patch. The original host script is preserved as qualification/live_call.py. The script depends on a privately provisioned badge and audio fixtures. The --once argument makes a paid call. Diagnostic capture preserved the speaker reference, but discarded raw mic audio, so the final interruption cannot be attributed conclusively.

## Repeatable local checks

With Lean 4.36, Node 24 or 26 and a C++17 compiler installed, run `npm ci --prefix backend` then `sh qualification/check.sh` from the repository root. Set LEAN to an absolute executable path if needed. This runs the eight proofs, host C++ checks, diagnostic patch check, TypeScript checks and 45 local relay tests. It requires no badge or API key. It does not replay the private recordings, build the ESP32 image or initiate a call.

## Paced candidate on the checkpoint branch

The current branch tip includes an experimental post-classifier veto and simulator changes beyond the installed December 18 release. For the pre-candidate release snapshot use 21a9fac. The production relay and the installed firmware were restored or left unchanged during this evaluation.

[Reproduction](contracts/evidence/pace-reproduction.json) · [Candidate](contracts/evidence/pace-candidate.json) · [Physical result](contracts/evidence/pace-wifi.json) · [Recognition replay](contracts/evidence/pace-recognition.json)

**The physical paced simulation failed qualification.** In a single 108-second exchange the badge played every number once through 50, with all voiced frames credited. It resumed at 7 after 6 and 13 after 12. Exactly two mutes occurred, both after the corresponding prompts. No audio frames were lost. Neither electrical stop can be credited. The words ended naturally before the mute commands at 288.125 and 250.875 ms. The second vote arrived during a pause. The synthesized number clips never exercised the new veto. The separate synchronized replay of the actual Live voice did.

The recognition window began 60 ms before nominal launch. The true acoustic onsets were 468.125 and 560.875 ms before nominal launch. The simulated provider picked prompt IDs 7 and 3 instead of 2 and 5. On the same stored raw microphone samples the original recognizer reproduced those wrong IDs. Adding the existing 60-frame pre-roll for pace only yielded all five correct IDs. This offline replay used the 8 kHz mic trace expanded by repetition, not the exact processed uplink. No second hardware run, paid model call or production rollout followed.

For the next qualification, require independent sustained speaker drive across each intended stop opportunity. A naturally finished word is insufficient. Verify counts separately against the DAC receipts and signal. The prior 24 failure cannot be declared resolved on live hardware from synthetic number playback alone.

## Combined simulator qualification, December 18

**Blocked before playback.** [The single Wi-Fi trial](contracts/evidence/combo-wifi.json) ran build 8d6a375d0c76 against the isolated simulator at 41b799e. The prompts came from the Mac speaker. The raw badge mic matched the count request at 2,807.375 ms. The provider-side recognizer instead chose prompt 6 at tick 297 with a peak-to-median ratio of 13.54. This requested a resume before any number had played. The missing checkpoint assertion failed inside the batch handler, which closes the socket on errors. The badge ended at 10.301 seconds. Neither interruption stimulus launched. No latency, self-interruption, answer or count result can be inferred.

The expanded raw 8 kHz mic trace ranked prompt 1 with a ratio of 109.27 using pre-roll. The actual processed provider audio was not retained, so the cause of the wrong ranking remains unknown. The simulator now records per-template scores, buffer duration and RMS without storing voice. The rejection regression supplies prompt 6 first. It reproduces the assertion on 41b799e. The new simulator rejects the invalid resume, fails scoring and accepts the subsequent count request without fabricating a checkpoint. Both offline lag cases still pass. No second hardware run or paid call was made. The normal app passed readback with protected ranges intact, the badge returned at volume 100 and the Mac returned to 50% muted.

For replay, stage qualification/combo in an ignored directory alongside the isolated simulator in stage/ and the private fixture dependencies. Run check.mjs and rejection.mjs from the workspace root with Node. The two 3-second passages after 6 and 12 are separate from the numbered clips. Receipt markers 635 and 1709 launch the two questions. The scoring script checks the electrical reference against the uninterrupted encoded passages, including at least 310 ms of expected drive. Pure paced number playback and the prior synchronized 24 regression remain separate evidence.

## Combined simulator qualification with spectral recognition, December 18

**Passed in one 108-second physical Wi-Fi session.** [Trial evidence](contracts/evidence/spectral-wifi.json) and [offline recognition checks](contracts/evidence/spectral-offline.json) apply to 2ad0c85 and isolated Vercel deployment dpl_HiXrGKgu9wmrmEy6cYB8eCDWKi1z. The firmware image was unchanged from the aborted trial. All five prompts matched the processed uplink. Both deliberately sustained passages were interrupted while the speaker was active. From measured microphone onset to sustained electrical silence the upper bounds were 127.25 and 119.375 ms, with at least 2,160 and 2,130 ms left respectively. These are bounds from the electrical reference, not room sound pressure.

The badge played “Four” after 6 and “Seven days” after 12. It resumed at 7 and 13. Playback receipts covered all voiced frames of both answers and every number from 1 through 50 exactly once. There were two requested cuts, no extra cuts, no gaps and no lost frames over 5,400 frames. All 13 checks passed. The added veto did not activate. The recorded Live voice regression at 24 remains separate offline evidence.

The simulator compares seven known prompts by matching centered, normalized spectral energy patterns. It accepts a score of at least 0.4 with a lead of at least 0.1 over the next candidate. Script position is unavailable to the matcher. The test uses recorded Mac speaker prompts at 88% and badge playback at 80. It does not qualify unrestricted speech recognition, GPT Live or the normal release firmware.

For offline reproduction run qualification/combo/recognition-test.mjs from private staging as above. Its two local mic fixtures are the archived 8 kHz mic channels expanded by repeating each sample three times. The exact processed audio of the aborted trial was unavailable. The codec case applies IMA round-trip and 11x gain to those samples. Supply deployment.txt in private staging to label the scoring output with the deployment actually exercised.

## Controlled GPT Live call following the simulator pass

**Failed.** [Measurements](contracts/evidence/live-qualified.json) cover one badge Wi-Fi session with the production Vercel relay dpl_CW73DqAjcx3Xfzu58rF4Ry9ZL9rE and gpt-live-1.1. The relay matched the deployment digest above. The simulator recognizer was excluded. The badge used the firmware sources at 786cccc with qualification/meter.patch to capture the codec reference and block badge reconnects. The Mac played the five recorded prompts at 88%, badge volume 80 in RAM. Lab mode bypassed memory writes and tool delegation. The two intentional cuts and one unexpected cut each replaced the upstream model session within that same badge call.

Offline Whisper small transcription of the electrical speaker reference yielded 1–5, Four, 6–11, Seven, and 12–44. Isolated answer windows 15.8–22.86 and 33.3–40.9 seconds confirmed both answers. The first interruption includes a clipped fragment in the overlapping audio. Relay logs independently show the two resume checkpoints and generated starts of 6 and 12. The last number transcribed was 44. Completion of that word is uncertain. The relay estimated 44 as the next number after the unexpected cut.

- At 15,220 ms the first question overlapped playback. TX muted 230 ms later, but the speaker reference was already below the qualification threshold. No verified stop time.
- At 33,010.5 ms the second question overlapped playback. TX muted after 119.5 ms. The electrical stop upper bound was 129.5 ms.
- The final prompt started acoustically at 41,094 ms. No further prompt played. On the 20 ms sample index the badge blocked response 5 at 91,280 ms, muted at 91,300 ms and observed cancellation at 91,420 ms. There were no gaps or lost frames. The local decision preceded relay cancellation. Raw mic audio was not retained, so echo and independent room noise cannot be distinguished. The badge did not reach 50.

Run qualification/score_live.py with the private capture directory to regenerate the electrical checks. The detector was unchanged. Do not equate the preceding simulator pass with live acceptance.

The normal build b95be51134ab was installed after measurement. App readback matched, protected regions stayed unchanged and the badge responded with its saved volume 100. The previous release f998395cee9a remains available locally for rollback. The Mac returned to 50% muted. The installed build is experimental.

## Automatic recovery of a quiet interruption

**Recovery passed. The combined latency qualification remains open.** [Physical Wi-Fi report](contracts/evidence/recover-wifi.json) · [Receipt audit](contracts/evidence/recover-receipts.json) · [Decision model](contracts/Provisional.lean)

Revision 718431f was staged on the isolated simulator dpl_7xdc7dNMrjhE2MvFEGZpWgir66gc with all paid providers removed. The production relay was unchanged. No detector, weights, thresholds or firmware sources changed. A scoped vote still immediately flushes badge playback. The relay holds the current reply for at most 40 incoming 20 ms frames, retaining pre-roll and uncredited audio. Existing Silero onset confirmation switches to the new turn. Silence restarts buffered playback with a new response ID on the same upstream connection. This can cause a pause. A short utterance that ends before the post-mute detector confirms it can be missed. Independent room speech may still confirm an interruption.

The Lean model checks expiry, speech priority, explicit cancellation, stale ownership and a decreasing quiet wait. It does not prove speech classification, network timing or the implementation. All ten Lean files, the C++ checks and 47 backend tests passed. The offline checks used 30 and 76 frames of lag. Each held the same provider for the injected fault and verified the received PCM for 45 through 50 against the source clips.

In the 108-second physical run, the simulator injected one scoped interruption request on the next tick after receipt of 44. This tests recovery from the decision, without attempting to recreate the unknown sound that caused the previous false trigger. The badge received the flush over Wi-Fi. The relay resumed after 800 ms and replayed the pending interval of 39 frames. There were 2,060 ms between the last voiced receipt for 44 and the first for 45. Each voiced frame of 44 through 50 had one receipt. No new prompt or provider session occurred after the fault. The badge played 1 through 50 in order, answered Four and Seven days, and resumed correctly at 7 and 13. Zero gaps or lost frames. Two real badge votes and one injected flush.

The first stop upper bound was 123.75 ms. The second mute command occurred after 95.25 ms but the electrical reference was below the pre-mute threshold. The strict stop check failed. The original qualification result is retained. No retest or tuning followed.

For offline reproduction, use qualification/recover in ignored private staging with the same dependencies as qualification/combo. Run check.mjs, then preflight.py with a mocked serial port. After a controlled capture, score.py uses deployment.txt and the private measurement files. audit.py independently checks the order and uniqueness of voiced receipts. Keep the fixture recordings, credential material and flash backups private.

## Staged GPT Live trial, December 19

**Failed, no promotion.** [Measurements and sanitized relay events](contracts/evidence/staged-live.json) cover one badge Wi-Fi session on staged deployment dpl_vDGoMrSxAJKpwKCjFtnbgjfY8DSi with the recovery code from 718431f. The production alias stayed on dpl_CW73DqAjcx3Xfzu58rF4Ry9ZL9rE. A temporary deployment-specific credential enabled a check-only upgrade before the paid session and was revoked afterward. No retry. The measured firmware differed from the prior metered app only in the staging connection, its authorization handshake and the WebSocket buffer size. No classifier, echo policy or threshold changes.

Both questions passed the sustained drive check at launch and at acoustic onset. The first mute command followed onset by 261.25 ms, the second by 397.375 ms. In both cases the electrical signal was already quiet before the mute. Neither stop qualifies. The firmware reported exactly two local requests and no additional interruption. The automatic recovery path was not exercised. No new conclusion about its 800 ms confirmation interval or the audible gap can be drawn.

The speaker reference contained 1–5, no answer to the first question, then 6–11, the answer seven, then 6–27. The reference was zero throughout 14.500–28.960 seconds. Both logged resume checkpoints and both generated starts were 6. The session ended abnormally after 83.223 seconds with METEREND 0 and relay close code 1006. That code alone does not establish which side failed. Microphone evidence covered all 4,156 capture frames with no all-zero frame or AFE gap. This does not establish successful interpretation of the first question or continuous delivery to the provider. No recorded audio frame loss or playout gaps preceded the disconnect.

The offline scorer initially indexed the NPZ archive as a structured array. Reading each named array before slicing fixed this error. The same saved measurement was then scored without changing acceptance criteria or replaying audio.

The original app b95be51134ab passed readback after restoration with all other regions unchanged. The badge responded at its saved volume of 100. Mac output returned to 50% muted.
