# Miss Minute · voice interruption under overlapping speech

**Decision for 17 December 2026 — keep the installed version.** Both new approaches failed offline. One can recover useful audio but still reacts to playback. The other reaches the local decision in 220 ms in a simple room and fails badly on independent recorded rooms. There is no evidence of a reliable sub-300 ms audible stop on this board.

[Open the interactive report](../../contracts/evidence/voice-interruptions.html) · [Local model and measurements](../paired-intent/README.md) · [Host contract](contract.md) · [Short commands](short-command.md) · [Dialogue protocol](dialogue.md)

All trials used local inference or a scripted provider. No OpenAI calls, live agent, remote deployment, device access, system audio, model sweep or adjustment of the scored detectors. No previously captured personal conversation was used. The C++ encoder and classifier were cross-compiled for ESP32-S3. Nothing in these directories is enabled by production firmware.

## Why these approaches

A reference microphone signal and raw human speech can both look like speech to a detector. A pitch or loudness test alone lacks a reliable way to tell them apart. In the [earlier audit](../overlap-audit/README.md), several fast decisions occurred while playback was silent or would have happened without the person. The new evaluation pairs every controlled mixture with its own speaker-only recording.

1. **Separate a waveform first.** [Westhausen and Meyer](https://arxiv.org/abs/2010.14337) estimate near speech from the microphone and the loudspeaker reference using two recurrent networks. The first operates on spectral magnitudes. The second uses a learned time-domain representation. The implementation uses the [upstream DTLN-AEC 256 models](https://github.com/breizhn/DTLN-aec/tree/9d24e128b4f409db18227b8babb343016625921f) unchanged on a local CPU. The original host speech policy decides whether the result warrants an interruption.
2. **Detect near speech directly on the badge.** [Microsoft's double-talk discriminator](https://jay-stokes.github.io/files/doubletalkIwaenc2007.pdf) and [Amazon's implicit echo cancellation study](https://arxiv.org/abs/2111.10639) motivate using both inputs directly for classification. We trained one small [local recurrent model](../paired-intent/README.md) to emit a decision from the existing firmware's paired spectral measurements. It runs without a host dependency for the decision itself. It still needs a usable microphone signal for the conversation. The integrated simulation keeps the host waveform separator for that purpose.

The work separates three responsibilities. The detector proposes a stop. A sequenced render queue decides when old audio can no longer play. A conversation controller hands the new utterance to a provider, tracks what has actually been rendered and fences stale responses. No reference signal identifies a human. A competing human voice triggered the unrelated-speech fixture. Reliable rejection of other people is outside this experiment.

## Streaming design

```text
24 kHz ADC   left mic + right mic + speaker reference, one sample clock
     |
     +-- firmware spectrum --> 48-unit GRU --> local decision (experimental)
     |
     +-- shared FIR --> 20 ms paired 16 kHz PCM --> CPU separator
                                                      |
                           separated audio <----------+--> host speech decision
                                   |                            |
                      24 kHz pre-roll and live frames    one decision source
                                   |                            |
                                   +----> liveConversation <----+
                                               |
                                   sequenced output and receipts
                                               |
                                    virtual speaker and queue
```

The [encoder](paired_capture.hpp) uses the [board slot layout](https://github.com/colombod/miss-minute/blob/ab9193da23dbb94b930c55b67dbe29ba6d77032a/docs/duplex.md). Slots 1 and 3 supply microphones, slot 0 supplies the electrical reference. Two 10 ms captures make one ordered packet. It carries a little-endian 32-bit sequence and two blocks of 320 signed 16-bit samples. Its payload is 64,200 bytes/s before framing and receipts, about 5.26 times the existing 244 bytes per 20 ms path. This is a separate offline transport format. It cannot be sent to the deployed endpoint as an existing badge packet.

[DuplexAec](DuplexAec.java) uses a 512-sample history with 128-sample advances. It maintains independent recurrent state across both stages, preserves 24 ms causal overlap-add delay and never sees the isolated target. [Online](online.py) accepts two or three complete hops per 20 ms input packet, retains up to 64 samples, and uses a 4 ms output reserve. The speech decision uses 32 ms blocks with three qualifying windows at 0.85, tonal rejection and 1,100 ms rearm. Resampling and the current conversation gain are handled independently of that decision. The host can keep 60 microphone packets for pre-roll.

The [session adapter](session.mjs) requires an explicit provider. It has no network listener, default live provider or API key. It checks sequence, receipt age and closure before delivering data to the real conversation code. The provider stand-in simulates readiness at 840 and 1,200 ms for two replacements. The worker does not reset acoustic state when an assistant reply is cut. Packet damage or a new connection requires a fresh stream. The local model's test bridge is for the offline harness only. A deployment would need an authenticated protocol and explicit ownership of queue retirement.

## What was measured

### Short commands

[Speech Commands v2](https://www.tensorflow.org/datasets/catalog/speech_commands) supplied 156 test speaker IDs saying “stop”. Each recording appears twice over a separately recorded room playback. There were 155 usable placements and one invalid session. The isolated control uses the same voice, location in time and gain. These are timed mixtures with human speech. The clipping guard applies equally across each comparison.

| Input | Strict pairs / planned | Fast events | Late | Missing | Speaker-only recordings that fired |
| --- | ---: | ---: | ---: | ---: | ---: |
| Voice alone | 35 / 156 | 93 / 310 | 147 | 70 | N/A |
| Voice over recorded playback | 17 / 156 | 76 / 310 | 111 | 123 | 43 / 156 |

Exactly 300 ms fails. A fast event is a timing coincidence until the control has been checked. Only 47 fast events came from mixtures with neither extra nor matched control triggers. A total of 189 of the 234 late or missed mixed attempts also failed the deadline in isolation. Fixing echo alone cannot establish that short utterances will be recognized quickly.

An independent offline Whisper small check recovered “stop” in 150 of 155 source recordings, 285 of 310 isolated outputs and 156 of 310 separated outputs under playback. It found the word in 41 mixed attempts with no detector event. **Only nine sessions passed the strict pair rule and also retained the word in both output windows.** The word check uses known clip windows. This diagnostic cannot act as a real-time decision or establish what a live provider would understand.

[Short-command evidence](../../contracts/evidence/neural-stop.json) · [Word evidence](../../contracts/evidence/neural-stop-words.json)

### Longer utterances

On 15 other matched rooms, the same real two-second excerpt was added at two confirmed active playback sites. At nominal 0 dB, 29 of 30 produced an event within two seconds. There were 19 under 300 ms, 16 in sessions with no extras or matching control events. Seven of 15 entire sessions passed. The unprocessed microphone baseline passed zero of 15. With the near voice 10 dB lower, four of 15 sessions passed. The responding nominal events had median 222 ms and interpolated P95 1,548 ms. A median that excludes the miss hides that tail.

On 32 real far-only recordings, the neural path reduced triggered files from 29 to nine and event count from 80 to 20. Six of those nine had estimated path delay above 200 ms. The [paper](https://arxiv.org/pdf/2010.14337) describes a 10–100 ms delay distribution for synthesized training echoes. The other three controls fired with much shorter estimates. Correlation alone cannot establish cause. No per-file alignment was applied to the host detector.

The existing synthetic playback and noise controls were silent on the host. Seven of 16 revised true-overlap events passed the original per-event rule. None of the eight complete two-event regression sessions passed. The separate unrelated human voice did trigger. These failures remain in the evidence.

[Primary trial](../../contracts/evidence/neural-overlap.json) · [Delay analysis](../../contracts/evidence/neural-diagnostics.json)

### Actual simultaneous speech

The [Microsoft AEC Challenge test set](https://github.com/microsoft/AEC-Challenge/tree/8f861f0f8ffca26a3d1d16f17f2594ea89abe7ac/datasets/test_set_icassp2022) includes real users talking as the device plays speech. The [collection paper](https://www.microsoft.com/en-us/research/wp-content/uploads/2022/07/0009107.pdf) describes two playback regions, a near-only interval and final-third scoring. The recordings do not provide precise human onset labels. Three disjoint groups of native recording IDs were used.

* On the original 32 files, sustained host activity coincided with active playback in six first regions and 32 final regions. That is 38 of 64, without assuming the person spoke in every region. Offline Whisper on the last ten seconds found 251 word occurrences in common between raw microphone and speaker, falling to 72 between separated output and speaker. There were 387 shared microphone and output occurrences left after subtracting the speaker vocabulary counts, spanning 26 files. Those are lexical proxies with unknown true transcripts.
* In 143 additional native files, 44 had a new host decision during sustained final-third playback. In the independent local classifier arm, 31 of 92 had such a decision. A new onset is a stricter event than sustained activity. An already active gate can have no new event. The arms use different rooms.
* The [independent timing audit](native-audit.md) compares original microphone words against the reference on all 267 natural recordings and 278 playback-only recordings. See the report for the control coincidences. This check uses stored decisions only. It cannot establish who spoke, exact delay or human intent.

### Conversation and queue

[Eight independent handoffs](../../contracts/evidence/neural-handoff.json) passed actual separated frames through the existing conversation engine and a local provider stand-in. Three of eight sessions handled both interruptions cleanly. Nine of 16 events beat 300 ms in sessions with clean controls and no extras. [Offline word checks](../../contracts/evidence/neural-handoff-words.json) matched 51 of 84 target word occurrences in replacement input. These clips keep playing regardless of the controller, so a separate feedback simulation is essential.

The [virtual room](dialogue.md) only recognized requests by matching forwarded audio. The [host path](../../contracts/evidence/neural-dialogue.json) answered both questions. Its first queue flush landed in a gap 900 ms after onset, and two later cuts occurred without new speech. It stopped on eight. The [local path](../../contracts/evidence/paired-dialogue.json) recognized all seven prompts. Both decisions arrived at 220 ms and both modeled queue cuts at 300 ms while playback was active. It reached fifty and suppressed an unsolicited fifty-one. [Receipts](../../contracts/evidence/paired-receipts.json) show 91.7% of the energy of seven and 88.2% of fourteen got through. The existing 90% rule resumed with eight and then repeated the interrupted fourteen. A map of unique number labels hides the repeat. Use the chronological receipt list.

### Timing and scope

The CPU worker measured a median of 1.127 ms and P99 of 1.261 ms per 32 ms block across 91,745 blocks, with one 221.5 ms outlier. The 20 ms transport test measured P99 of about 1 ms and a maximum of 2 ms over 19,180 packets. These are different runs and different clocks. They exclude Wi-Fi and the physical speaker. Adding only a previous 76 ms median network round trip to the eight handoff sessions would leave two passing pairs. That is a hypothetical calculation. The previous network test used a different payload and batching.

The [Waveshare board](https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.85B) has 8 MB PSRAM. The two unchanged host weight files total 15,543,948 bytes. This path was implemented on a CPU worker, with no claim that the full stack fits the board. The capture object compiled to 780 bytes of text and 1,436 bytes of static storage. Its host build matched 2,048 packets from the firmware reference implementation. The [Lean model](../../contracts/NeuralCapture.lean) covers the packet, timing and buffering invariants. It makes no claim of recognition accuracy.

## Reproduction without re-scoring

See [local setup and integrity checks](verification.md). The published ledgers are the authoritative results, including the misses. The next missing evidence is a synchronized, separately labeled corpus of the actual board's microphone channels, electrical playback, control-only sound, independently timed human speech and measured speaker drain at different volume levels. The existing lab can capture a temporary average of the two microphones and the electrical reference. It did not supply that corpus. No hardware run is authorized by these failed gates.
