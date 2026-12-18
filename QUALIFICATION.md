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
