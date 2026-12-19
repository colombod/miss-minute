# Paced counting and interruption tests

The [third live conversation](third-live-test.md) supplied the regression. No new provider calls are needed for these checks.

## Counting

The parser normalized “fifty, one number per second” into “fifty one number per second” and could interpret that as 51. The regression reproduces this with the scripted request. The exact live input transcript was unavailable. The parser now separates the rate phrase before matching the endpoint. Explicit compound endpoints such as “fifty-one” remain valid.

For paced ascending English counts from one through targets 1–99, the gateway requires the ordered transcript, enough separate voiced regions and a pause before it suppresses extra frames. It leaves already queued badge audio intact. Playback receipts determine resume progress. New speech releases the suppression so that an independent answer can include numbers. Rapid speech with merged numbers, split syllables and late or incorrect transcripts can still defeat the alignment.

Replay of the prior selected speaker waveform with a reconstructed transcript and immediate receipts stopped at 99.540 s between 50 and 51. This exercises the boundary with recorded timing. It cannot establish what a future live model will generate.

## Interruption

The fast path needs a rise above recent low-band energy, two adjacent broadband frames, evidence above the playback reference and an echo veto check. Strong correlation includes half-sample lags. The local reduction is reversible while the host confirms speech.

The strict criterion is under 300 ms for **every** prompt from microphone correlation to the beginning of 100 ms of low speaker drive. The continuous test requires drive below 16% of the preceding 200 ms median with a small absolute floor. It also checks for rebound, missed or extra mutes and cuts, clipped audio, dropped frames and reboots. Drive is an electrical reference. Room sound decay and a remote service's cancellation delay are separate measurements.

[Evidence](../contracts/evidence/endpoint/) retains intermediate trials. Each continuous run used ten alternating pairs of the same two locally synthesized questions over badge speech, volume 80. The baseline had 0/20 under deadline. The fast and pair variants had 16 and 15 with unexpected reductions. The half-sample variant reached 19 with one late prompt. The upper-band change had 18 with two reductions before the prompts. Requiring the upper band to match the reference gave 20/20 then 18/20. The second run had stops at 325 and 768 ms. These failures remain in guard.json and guard-repeat.json.

The revised detector allows up to one eighth masking in that band only when the low band also reaches half of its reference. In parallel it can shorten the delayed echo-cancelled vote by one frame. That requires adjacent voiced frames, three aligned raw observations, and post-projection energy above both a room-dependent minimum and one sixteenth of the delayed reference energy. Removing the energy check caused 15 unintended reductions in simulation.

The host simulator now rejects exactly 300 ms. The preceding build hit that boundary in 579 of 606 quiet-input mixtures. The revised detector reached at most 280 ms from clip start across 606 mixtures each at gains 0.14, 0.35 and 0.50 without a speaker-only reduction. These tests force voice activity detection high, model the acoustic path, and measure a decision. Only the physical test uses microphone arrival and speaker drive for the strict deadline.

## Reproduction

Run `HOST_ONLY=1 sh contracts/check-voice.sh` with Lean in PATH, the local audio fixtures and backend dependencies. Run `PYTHONPATH=scripts python scripts/test_gate_c_loop.py` for the accelerated conversation with a local provider. The badge lab uses `scripts/endpoint_latency.py` twice on separate boots, `scripts/gate_c.py` with the Gate C voice fixtures and `scripts/gate_c_noise.py` with seed 20261216. The recorded interruption runs also collected diagnostic spectral bands privately. USB carries the test protocol and enables the wireless audio processing path. The provider plays prerecorded answers and attempts an extra 51 before the follow-up. No live recognition, model reasoning or Wi-Fi transport is being scored.

## Background noise

The first residual-energy build (res1, res2, res-count and res-noise) passed the counting sequence but had one pre-prompt mute in the repeat. Five fan clips and one modulated tone caused reductions. One of these became a cut. The subsequent firmware compares the candidate against the preceding 200 ms of low-band activity, discounting the concurrent speaker contribution. Both candidate frames are excluded from that baseline. This supplements the short rise check and a higher mid-band margin. The previous false reductions remain in the evidence directory.

The background-only version (floor) had nine and six late stops, one early cancellation during counting and two unintended reductions during the noise run. The first consonant-assisted version (sp) passed the counting session, but had a premature mute in the first sustained run, four late prompts in the repeat and three unintended reductions in the noise test. The tests score all unplanned reductions, including those outside the scheduled noise. The room was uncontrolled.

The dual-band version looks for independent frication around 3.75–3.94 or 9.56–10.13 kHz from 60–240 ms before two adjacent vowel frames. A rise above the recent low-band background or independent upper energy is required. A hiss in isolation does not qualify. The delayed periodicity path ignores heavily bass-dominated frames. Both spoken interruptions start with “Stop”. This is a limited prompt set. The test does not establish arbitrary wake words, human voices, every speaker level or other rooms.

## Disposition — offline only, qualification failed

The dual-band build had one 755 ms miss and a separate unintended mute in the repeat. Its counting test had a premature quiet interval and a noise reduction. The noise challenge recorded seven reductions and three cuts.

The last installed lab build (474660c8feba, ELF ID fc83e877) played 1–50 with transitions 7 → 8 and 14 → 15. It rejected the injected 51 and handled the follow-up. Stops measured 175.5 and 189.5 ms. The two sustained runs failed. One prompt lacked overlap because of an unwanted mute. One took 804 ms in the repeat. The noise test was stopped. The evidence checker deliberately rejects incomplete evidence. A subsequent change to adjacent-frame scoring was exercised on the host only. Do not treat this as a release or as evidence of live service behavior.
