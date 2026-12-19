# Gate D · wireless acceptance contract

**Passed under the revised scope.** The original criteria were frozen before acquisition on 2026-12-15. The user subsequently removed the Mobile hotspot hotspot check. One authenticated battery boot over either Wi-Fi profile is sufficient. Home network supplied that evidence. Mobile hotspot is unverified and excluded from this result. Keep the 0.7.10 frozen baseline, the Mac network and the production service unchanged. The Mac may supply acoustic stimuli and passively measure the badge. No audio transport through the Mac. Use a separate wintermute qualification project, private synthetic assets, ephemeral test identity and no inference SDK or production credentials.

| Group | Required evidence |
|---|---|
| D1 | Battery boot without USB, Wi-Fi link to Vercel via either saved network, negative TLS and missing, invalid and foreign workspace token tests |
| D2 | 20 ms frames, 60 ms batches, measured batch RTT median ≤100 ms and p95 ≤200 ms, no losses, duplicates, underruns or disconnects under ordinary conditions, ≥120 s continuous conversation and ≥30 min across sessions |
| D3 | Repeat A (3 × 303 s at 65/72/80), B (≥19/20 low by 300 ms, 20/20 confirmed by 1200 ms, no rebound or false controls), C (60 disturbances and two consecutive exact seven-turn sessions) over WSS |
| D4 | Inject extra 50/100/200 ms delay, bounded jitter, 500 ms stalled return, 2 s outage, closure, repeated failures, stale frames and tap during repair. No unbounded retries, replay or deadline extension. Measure gaps separately under faults |
| D5 | Preserve delivered count across a disrupted conversation, resume after two questions and cuts, count through fifty and accept the next request |
| D6 | Restart with pending synthetic results. Preserve ordering, redeliver incomplete items, never acknowledge before playback, duplicate work or activate capture for an alert |
| D7 | Lean model, negative tests, artifact hashes, firmware rollback and verified settings. Reject any paid provider path |

Batch RTT starts at the last frame in a batch and ends at its return on the device. Also retain per-frame delay including batching. Distinguish device speaker drive, local mute and cancellation. Model proofs assume observed events and do not establish device behaviour.

## Earlier 0.7.11 wireless bench, 15 December 2026

**Superseded.** [Aggregate observations](../contracts/evidence/gate-d-0.7.11/) are a partial record. The presence of individual passing cases does not qualify the build. Retain the rejected records alongside them. The 0.7.10 USB baseline remains separate.

The badge initiates authenticated WSS to the dedicated miss-minute-gate-d project. The Mac arms trials, plays external acoustic stimuli and measures USB telemetry. During these instrumented trials it receives downsampled microphone and reference data for in-memory alignment. Only aggregate observations are saved. The live transport is over Wi-Fi. Test sessions use a closed vocabulary and prerecorded speech. The isolated project has its own private Blob store and signed, expiring identity. The staging script removes provider clients, account access and external actions. Neither a real model nor Wrath participates. This says nothing about actual model comprehension. The separate regular build has no bench endpoint or diagnostic commands.

The badge uses a 20 MHz station channel and marks the voice socket with DSCP EF. The audio path can briefly lower speaker output before the server decides to cancel. A cut clears that hold. For a sustained voiced run the wireless buffer can wait for 70 frames (1.4 seconds of audio). Complete short phrases can begin sooner. That extra startup cost is separate from network RTT. The earlier candidate was instrumented image b67b975c08ad320bcd617814ea941af53c1a4ad42e953f6c0f26f7f6d06d22de, runtime prefix 869f757e, paired with staged source 5a6b60e7b6a9b8df2eb84e2630f5f0d1b84df2ff95ed73e1e20c2ad978513d5b.

* Echo control used two external playbacks of the same follow-up. The initial checker measured one cancellation at 1,200 ms from Mac launch and rejected it. The wireless checker now starts at independently measured microphone arrival, as for Gate B. USB injection retains its original clock. The three following 303-second runs had zero dips, stops or gaps. Median / p95 / max batch RTT in ms were 80 / 130 / 919 at 65, 77 / 126 / 1047 at 72 and 81 / 131 / 1015 at 80.
* On the original 5.4-second spacing, two speech probes encountered silence. The server waits 2.4 seconds after each cut, then the badge rebuilds its reserve. The wireless speech schedule now starts at 4.2 seconds with 8.4 seconds between probes, the same amplitude 0.25 and the same overlap, latency, confidence and cancellation conditions. The first longer attempt had 17 timely drops and 19 confirmed cuts. The separate three noise controls passed with the Gate C locator restricted to the known noise bed. Earlier broadband alignment missed one stimulus.
* The 60-disturbance challenge initially had no unwanted cuts but a 35-frame playout loss. The repeat had a cut at 64.02 seconds and insufficient returned batches. That repeat reported zero repairs. A shortfall of observed batches alone cannot establish disconnection.
* Both consecutive sessions (session6 and session7) delivered 1–50 with boundaries 7/8 and 14/15 and the final follow-up. In resume3 the lab server saved the acknowledged count then terminated the link. A second link restored 14 and continued at 15. This tests the simulator checkpoint and actual badge repair, not durable production session recovery.
* The first 50 ms fault trial experienced an additional stall and failed. The repeat and the 100 and 200 ms delay, bounded jitter, 500 ms stall, closure, outage, repeated failure and stop-during-repair trials passed individually. Stop is injected at the gesture handler boundary. This does not measure capacitive touch.
* The original delivery trial was on an earlier app. The final candidate requires its own reboot and acknowledgement sequence. Battery reception requires two distinct boots with USB absent, one per network.

The offline checker runs with the matching private lab binary and staged source manifest. Use scripts/replay_gate_d.py with the evidence directory, binary and staged JSON as arguments. It rejects missing scenarios, mixed app hashes, incomplete delivery and missing battery observations. Keep the binary, credential files and raw audio out of the evidence directory.

## Revised detector and wireless evidence

The [candidate](../contracts/evidence/gate-d-0.7.11/candidate/) uses instrumented image `e8536395d1693eef82c0326c8c3e821905ed4930f83ea58a2bc774bf617ca9bb` and staged source `3580130f0377a52739e9c089f534acd109019c9baabc0088a79bc0d5bf204b48` on isolated deployment `dpl_FFXEYMLNoacL3jcqKnaY42TGkPmz`. The companion regular binary is `9a9ecadfb7b6f9b41670b4d42d654958d6a1d246d9406a7046e3d29ee6130d8b`. Earlier trials above used a different binary. Neither deployment nor qualification of the production backend is implied.

### Observations and changes

Captured band energies showed weak individual onset frames under strong electrical reference. A single-frame comparison lost vowels split over two frames. Low harmonics, their neighbours and leakage-relative power now corroborate one another across frames. The original upper-band path requires repeated low-frequency evidence. The new rules were tuned with these voices. A 93-second shadow run with 18 fresh disturbances measured a maximum middle-band value of 271. That observation bounds the example in Lean, not arbitrary future noise.

The first correction could remain weak after speaker drive fell. The badge continues running echo cancellation, with a second 100 ms delay line for the averaged microphones. It selects that line only during overlap with actual mute and eight consecutive quiet-reference frames. A cut, loss of the mute or reference activity invalidates eligibility. The isolated backend also permits six consecutive frames of device voice detection, local attenuation and non-tonal microphone energy to corroborate a correction. That alternative reuses the ordinary pre-roll and rearm. Changes were evaluated together. No single component was independently shown to cause every improvement.

| Test | Result |
|---|---|
| 20 external interruptions | 20 timely low outputs, median 167 ms, p95 270 ms, max 271 ms. All confirmations within 587 ms, no rebound |
| 3 noise controls and 60 separate disturbances | All independently localized, zero cuts or reductions |
| 3 independent 303-second speaker runs | Zero false reductions, gaps or cuts at 65, 72 and 80 |
| Two consecutive seven-turn conversations | Both resumed at 8 and 15 and delivered 50 followed by the last answer |
| Disrupted conversation | Restored 14 after 109 repair frames, then delivered 15 through 50 and the follow-up |
| Normal transport | 2,083,679 ms across accepted sessions, medians 79–88 ms, p95 117–184 ms |
| Failure injection | Nine scenarios verified, including retry exhaustion and stop at the coordinator boundary |
| Synthetic delivery | Two unique jobs, duplicate submissions and out-of-order acknowledgement rejected, interrupted playback retained, reboot and ordered completion verified |

The [rejected attempts](../contracts/evidence/gate-d-0.7.11/candidate/rejected/) on this same revision matter. The second initial session had p95 224 ms. The first recovery trial exceeded the cancellation limit by 34 ms. A continuous run stopped early after a cut and gap. The first 50 ms delay trial encountered a 2.94-second return and an underrun. Repeats passed. The normal-duration result totals accepted sessions, not all attempts. There is still exposure to stalls longer than the reserve and to unclassified room sounds. No claim is made about silent operation in every room, perceived loudness, recognition of untrained speech or live model latency.

### Battery evidence and restore

The 15-minute link monitor recorded boot `3969be4e` with USB absent on the non-Mobile hotspot profile (Home network) and boot `17ffe0c5` with USB present on that profile. No Mobile hotspot battery heartbeat was observed. This does not distinguish failure to associate from failure to reach the authenticated endpoint or returning to Home network before a poll.

The installer subsequently wrote only the regular 0.7.11 app. It verified the complete app readback and unchanged protected ranges. Boot `11a0d49f` stayed stable through the transition to online, with the gateway selected, pairing present, two saved profiles including Mobile hotspot, and volume 80. No live conversation was opened. The tested server changes are isolated from the production service. Repeating the battery check requires the private instrumented app and valid lab credential. Do not treat an ordinary production call as evidence for this test.

### Battery record audit

After the timed run, the isolated deployment `dpl_J4BMAhmwL72kuuqdykUevLY5Mf8o` added an administrator-only battery index. The only staged file changed was `api/fixture.mjs`. Device and foreign-workspace tokens returned HTTP 401 on that route. The [private store audit](../contracts/evidence/gate-d-0.7.11/candidate/battery-history.json) found only the Home network battery entry. The earlier latest-record polling could have missed a transient observation, but no separate Mobile hotspot record was stored. Run `.private/tools/bin/python scripts/gate_d_delivery.py history` to recheck the store without starting a call. Keep the original test deployment manifest for voice evidence.

The revised offline verifier passed all 21 selected trials and the delivery and Home network battery checks. The archived source snapshot predates the scope revision. Use the current verifier with the archived binaries and manifest as described in [release evidence](../contracts/evidence.md).
