# Miss Minute full-duplex decision

A person interrupts an ongoing count twice with ordinary speech. Both corrections must reach the assistant from their first syllable. No tap should be needed to ask another question. A knock, the assistant's own voice, a delayed transcript or a late Eve result must never authorize a new action. Count resumption is an estimate based on rendered speech segments, never the number of tokens generated.

## Baseline and evidence

Use Waveshare's exact **1.85B** factory implementation at [5a98b8d](https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/tree/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/factory/components). Git blob IDs verified for the [app](https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/blob/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/factory/components/AIChats/XiaozhiApp.cpp#L1919-L1960), [processor](https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/blob/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/factory/components/AIChats/XiaozhiAudioProcessor.cpp#L446-L466) and board driver. Compare the locally extended bsp_extra to [factory open_codecs](https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/blob/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/factory/components/bsp_extra/src/bsp_board_extra.cpp#L43-L84).

| Boundary | Waveshare | 0.6.8 | Wi-Fi voice 0.7.x |
|---|---|---|---|
| ADC | Xiaozhi owner, 24 kHz, packed 4×16, slots 1/3 microphones and 0 speaker reference | Recorder stereo, no reference | Factory owner and slots only during calls |
| Scheduling | Core 0 RX priority 8, TX 6, encoder 2, separate AFE worker | One unpinned priority 5 read/exchange/write loop | RX and TX as factory, DSP and packet coordinator core 1, TLS separate |
| Echo | MMR front end, 16 kHz, ESP-SR | Server estimates echo after lossy transmission | ESP-SR 2.4.7 MR front end, 16 kHz, synchronized mic mix and hardware reference, FD low cost AEC and embedded VADNet. No WakeNet or new model partition |
| Output | Stereo 32-bit, generation checked. Wake-word abort and VAD logging are separate | Stereo 16-bit. Cut flushes a queue but leaves provider eligible | Stereo 32-bit, 10 ms submission checks, independently retire stale provider and device queues |

The recorder path and serial dependency are observed in source. A write taking 200 ms can hold up ten 20 ms reads. Whether it did in a specific conversation is unknown. A second failure is independent of CPU assignment. A delayed transcript plus quiet frames or a timeout reopens the prior provider stream. A late speech packet is then indistinguishable from a fresh answer.

## Why the live path combines the microphones

The [vendor configuration](https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/blob/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/factory/sdkconfig.defaults) also matters. Retain the 240 MHz CPU, 32 KiB instruction cache, 64 KiB data cache, 64-byte data lines, external instruction fetching and external TLS allocation. The task queues and TX stack use external RAM. RX keeps an internal stack. Check allocation before use. The project embeds the ESP-SR VADNet model at build time using the pinned component’s packer. The build table matches the backup. Only the installer’s verified app range may be written.

[Espressif’s benchmark](https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/benchmark/README.html) treats one mic plus reference and two mics plus reference separately. The following are observations on this badge with the same ten-second synthetic echo fixture. The input driver and output driver were simulated. Results cover concurrent scheduling and signal processing under the running UI, not codec performance.

| Profile | RX blocks lost out of 1,000 | Longest measured feed and fetch iteration |
| --- | ---: | ---: |
| 0.7.1 factory MMR with smaller caches and shared core 1 processing | 413 | 100.9 ms |
| 0.7.2 factory MMR with factory caches and split worker placement | 228 | 74.4 ms |
| 0.7.2 MR with combined mics and FD echo mode | 0 | 26.8 ms |

The backtrace during saturation entered the AEC FFT through afe_feed. Cache and worker placement changed together, so this comparison cannot attribute the improvement to either in isolation. MMR also used a different AEC mode. MR retains both physical microphones, trading away independent spatial processing. Separate capture queues handle bursts. An unbounded queue would increase delay when average processing misses real time. The failed MMR configuration was removed from the live path.

## Ownership and order

```mermaid
flowchart LR
  ADC["ES7210 · MIC1 MIC2 REF"] --> RX["RX 10 ms · core 0"]
  RX --> Q["bounded capture queue"] --> DSP["core 1 · mix and AEC feed"]
  DSP --> AFE["ESP-SR · core 0 preferred · VADNet"]
  AFE --> C["call coordinator · 20 ms"]
  C --> T["bounded playback queue"] --> TX["TX 10 ms · core 0"] --> DAC["ES8311"]
  DAC -. hardware reference .-> ADC
  C <-->|IMA3 and receipts| TLS["TLS worker"]
  TLS <-->|authenticated WSS| G["Vercel · speech gate and call state"]
  G <-->|replaceable upstream| L["GPT Live"]
  G <--> E["Eve · memory and jobs"] --> W["private Wrath bridge"]
```

Only the coordinator touches playout while connected. RX never waits for TX or TLS. No full queue may block RX. Overflow must be counted and surfaced, never silently acknowledged. Stop signals both owners, waits for exit, mutes and closes the codec, then restores recorder ownership. Reconnect invalidates queued output before the repair worker owns the link. USB and legacy protocols stay separate.

Local speech evidence can attenuate playback temporarily. It cannot discard an answer or start work. Server confirmation requires independent sustained acoustic evidence on echo-cleaned audio. Only one echo canceller runs. Unconfirmed noise lets playback recover. Never feed an attenuated or failed write back as a full render receipt. A completed write means DMA submission, not acoustic proof. Account separately for up to one in-flight write and DMA tail. Conditional example budget after detection is 10 ms scheduling plus 10 ms block plus 60 ms DMA. Detection, codec group delay and network confirmation require measurements. No finite Internet latency guarantee follows.

On confirmation, preserve the unconsumed pre-roll exactly once, fence old provider callbacks **before** shutdown, discard queued speech, send ordered cut bit 8, and keep the authenticated device link open. Bounded microphone backlog drains after startup. Filter stale render ages across the cut. Invalidate pending presentation callbacks and unheard drafts without undoing accepted work. Restore limited context as quoted data. The [Live primary stream](https://developers.openai.com/api/docs/guides/voice-websockets) lacks a per-response playback fence and [steering acknowledgment is insufficient](https://developers.openai.com/api/docs/guides/voice-server-controls). Replacement costs a handshake and loses hidden context. A migration to [Realtime with explicit truncation](https://developers.openai.com/api/docs/guides/realtime-conversations) is a separate provider decision.

## Packet and decision boundaries

The badge requests fd1 using X-Minute-Audio with adaptive IMA3 and sparse responses. Three independent 244-byte frames carry 60 ms of audio. The last high nibble is unused by 479 ADPCM codes. On fd1 the nibble carries a format marker (8), initial echo match (4), previous attenuation (2) and VADNet activity (1). The separate control byte is unchanged. Value 255 means tap, zero gives no receipt, and 1 through 254 specify the age of a completed full-gain write.

At startup the ESP-SR residual can sound like speech to both classifiers. Compare 4 kHz raw microphone and reference samples across 0–40 ms delay only during the first 25 active reference frames. A normalized correlation over 0.65 at adequate energy marks ten frames of possible leakage. An overlap match suppresses the classifier input. Ordinary listening ignores that veto. The guard may delay speech during initial convergence. Local reduction to one sixteenth requires VADNet plus five sustained 20 ms frames, each above RMS 30 and within 6 dB of recent peak power. It expires after ten frames without support or immediately on a cut or silence. The guard and thresholds are engineering choices from synthetic replays. They are not room calibration.

Vercel applies Silero only during rendered speech and its tail. It requires three consecutive 32 ms speech windows scoring at least 0.85, nonzero and non-tonal. On marked fd1 input, the local and remote votes must agree within ten 20 ms frames, in either order. During confirmed playback the local vote requires attenuation. In the 600 ms tail it can come from VADNet alone only after confirmed delivery, with no pending speech or receipt gap. A repeated or expired receipt cannot extend playback. Clear both votes on reset. Preserve up to 480 ms pre-roll on fd1. The handshake input queue is limited to 350 blocks, with at most two submissions per tick. The old 0.6.x wire path retains its separate server echo filter and legacy timeout. Never send cleaned fd1 input through it.

## Reference implementation boundaries

Match the vendor board configuration even when the network protocol differs. In particular, the four ADC channels occupy two physical I2S slots. The channel mask in open_codecs describes those slots. It does not choose which two microphones to mix. The ADC samples and reference must share the same clock before conversion. The [factory voice processor](https://github.com/waveshareteam/ESP32-S3-Touch-LCD-1.85B/blob/5a98b8da1948340c07032a408ac0d93c47ca558f/examples/factory/components/AIChats/XiaozhiAudioProcessor.cpp#L446-L466) enables wake-word processing. Miss Minute uses touch to start a conversation. A local VAD transition is insufficient authority to end an answer or start a new one.

Calibrate in layers. First replay echo only, impulses, room reflections, fan noise and single and double talk into the badge. Retain the cleaned samples and event bits. Next feed those exact results to the session tests with deliberately late speech from retired providers. Finally use the authenticated WebSocket check with the same input and an isolated artificial provider. This checks the badge transport and real gateway code without billing a model or creating an Eve turn. The injected reference remains synthetic even in this last step. A separate acoustic test would require a calibrated source and independent measurement of the speaker.

## Verification boundary

Lean models events at admission boundaries. Scheduling fairness, a valid physical MIC3 signal, classifier accuracy, atomic visibility on hardware, actual DMA tail and provider behavior are empirical obligations. Adversarial fixtures must cover old callbacks after two interruptions, stalled TX, corrupted or missing receipts, repeated reconnect, noise and echo alone, double talk and the first word of the next question. Require no lost RX blocks or false cuts during the test, record detection-to-attenuation separately from onset-to-acoustic-stop, and compare the last audible number to the resume point. Offline fixtures cannot certify the room. Keep hardware release separate until these claims have evidence.

## Network selection and reproducibility

The first five streams passed on one access point. All eight full-load streams after restart on the weaker access point failed. See the [dated observations](../contracts/evidence.md). Using [ESP-IDF station scanning and AP selection](https://docs.espressif.com/projects/esp-idf/en/v5.5.4/esp32s3/api-reference/network/esp_wifi.html), 0.7.6 scans the requested SSID explicitly before associating. It prefers the strongest eligible personal-network candidate at or above −78 dBm among the returned records. The threshold lies between the measured groups. It is a preference, never a minimum for connecting. A weak result permits one more scan. Missing or weak candidates fall back to normal association. The specific radio is selected only in RAM, with the hint cleared on disconnect. Scanning adds startup time and does not provide seamless mid-call roaming.

Run the offline contract checks with Lean 4.36.0, installed backend dependencies and the project ESP-IDF environment. The last two commands below require a backed-up paired badge with the matching diagnostic firmware, the authenticated check deployment and local synthetic clips. The USB host supplies those clips. The badge itself owns Wi-Fi and TLS. No personal recording is needed.

```sh
sh contracts/check-voice.sh
.private/tools/bin/python scripts/duplex_lab.py wire talk-link noise-link
.private/tools/bin/python scripts/duplex_lab.py talk-soft-link echo-late-link
```

Record the boot ID at the start of each group. Require it to stay the same inside each group and change across a restart. Count a negative control as a failure even if it only attenuates audio. Reject cut times beyond the 800 ms test window or with no preceding local decision in the scripted double-talk cases. The 800 ms limit catches missed or badly delayed events. It is not a conversational quality target.

## Physical bench

The temporary instrument in `firmware/main/acoustic.inc` runs the real ADC, DAC, front end, receipt and playout code. Build it only with `sh scripts/build_acoustic.sh` into the separate build-acoustic directory. The regular image omits ROOM. Verify the app-only installation and protected ranges using the original dual backup and the last installed image receipt. Restore a verified regular image immediately after testing. The instrument accepts USB microphone access with the current boot identifier. This is a test interlock, not authentication. Keep the hardware under local control.

The USB host in `scripts/acoustic.py` exchanges three frames at a time with the local Node check provider. The badge plays previously generated speech, while the Mac supplies the independent near-end clip. A tap or a failed host exchange ends the test. Audio samples stay in process memory. Only metrics should be retained. Use the private synthetic sweep, stop and follow clips. With an unmuted Mac and an authorized, instrumented badge, run a short echo control before longer speaker tests.

```sh
.private/tools/bin/python scripts/acoustic.py echo 12
.private/tools/bin/python scripts/acoustic.py noise 3
.private/tools/bin/python scripts/acoustic.py speech 20
.private/tools/bin/python scripts/acoustic.py echo 300
```

The timing estimate locates the known Mac stimulus in the badge microphone stream using phase correlation. It looks for a sustained fall in the hardware reference, with a separate software cut check. This estimates attenuation of the speaker drive. A calibrated measurement microphone would be needed for independent room sound pressure and audible stop time. The noise stimulus combines synthetic clicks, impacts and modulated tones. No real keyboard, music or background conversation is represented. The USB exchange is synchronous and may introduce timing overhead. Reject runs with loss or AFE gaps. No live model or Wi-Fi is involved in this bench conversation.

For offline comparisons, `node backend/test/duplex-session.mjs --echo-soak --turn-soak` uses a virtual clock. Prefix with `TRIAL_SUSTAINED=1` for the six-window comparison. Only this test runner opts into the experimental gate. A strict missed-event assertion intentionally exposes regressions even at 19/20. The hardware host uses the default detector.

The laboratory gain profiles select microphone and reference gains independently. Profile 0 reproduces the former 30/0 dB input pair. Profile 1 uses 24/0 dB, profile 2 uses 30/24 dB, and profile 3 uses 24/24 dB. The speaker volume is unchanged. Record the speaker setting next to every trial. The local host scales the generated Mac WAVs by 0.15 by default and leaves the system volume alone. This is a relative setting, not a sound pressure calibration.

The optional mix-speech and mix-noise modes add prerecorded samples directly to both ADC mic streams before preprocessing. They preserve the real reference signal but bypass propagation from the external source to the microphones. Use them only for comparison with real speaker trials. The timing origin is the sample counter for injected clips. In independent acoustic speech trials the timing origin comes from correlation against the Mac waveform captured in the badge microphones. In both tests the speaker measurement is a drop in the analog reference envelope below 16% of its preceding median for at least 100 ms. This measures speaker drive and has a 10 ms time grid. A software cut is a separate 20 ms event.

### Near speech during a provisional mute

A response-scoped vote starts the existing 40-frame confirmation window. Each input frame is 20 ms. Previously, the fallback needed simultaneous mute and duck for eight electrically quiet frames. The scoped playback owner inhibited duck and a local cut could erase quiet history first. As a result, a real question could produce a local mute followed by automatic continuation over the speaker.

The badge now tracks eligibility across the queue flush. Only eight consecutive quiet-reference frames with the startup echo guard clear can select the delayed microphone pair. Any nonquiet reference invalidates that run. A new response, explicit stop, or reconnect cancels eligibility. This does not alter classifier parameters. The relay uses independent speech evidence during this window. A confirmed utterance replaces the upstream conversation and carries microphone pre-roll. Unconfirmed votes replay retained audio with its original word membership. Confirmation duration and audible pause are different quantities.

### First physical output and reply ownership

TX selection can precede physical playback. In the first timed microphone trial the new reply was selected 60 ms before its first nonquiet reference. A premature mute clipped the onset of the first word after resuming. The capture worker now assigns a fresh reply ID only when a complete 20 ms reference frame exceeds the existing quiet criterion. It retains that ID across pauses. Microphone and reference samples continue through the worker unchanged. This corrects the time at which the detector can act on a new reply without retuning its evidence or delaying every word. The invariant is in WifiScope.lean with boundary and ID transition checks in test_pause.cpp.
