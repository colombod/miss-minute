# Wi-Fi simulation on the physical badge

[Measurement ledger](evidence/wifi-simulated.json) · [Vercel test deployment](https://vercel.com/wintermute-team/miss-minute-gate-d/HAGQ36TNJjdrp3T8PwSJWaRcMEsD)

One 48-second run on 18 December 2026 used the ESP32-S3 microphone and speaker, the saved Wi-Fi network and a direct authenticated WebSocket to the isolated miss-minute-gate-d relay in fra1. The Mac played prerecorded prompts acoustically and collected USB telemetry. The scripted provider matches microphone audio against known prompts. It does not evaluate arbitrary speech comprehension or model response time. The deployment excludes the OpenAI client and Eve lookup. The existing lab credential expires on 22 December. No production deployment or detector tuning.

The relay recognized five prompts in order. The first count completed seven and began eight. The badge interrupted playback, answered four and resumed at eight. The second interruption occurred during fourteen. The badge answered seven days, then answered green to the hands-free follow-up about grass. All three answer clips had complete voiced-frame receipts and matching electrical playback envelopes. No extra cut, duplicate microphone frame detected by the simulator, reconnect, clip or lost classifier frame was recorded. All 2,400 detector frames ran.

| Measured from incoming speech | First | Second |
|---|---:|---:|
| Badge mute command | 814 ms | 109.75 ms |
| Sustained speaker-drive stop upper bound | 824 ms | 119.75 ms |
| Relay cut observed on badge | 934 ms | 209.75 ms |

Speech arrival was aligned by correlation with the known microphone prompt. Speaker-drive timing uses 10 ms electrical reference bins with 100 ms of sustained attenuation. It does not measure sound pressure. Only the second stop met the strict 300 ms limit. The first elapsed 814 ms before local mute and a further 120 ms before the relay cut was observed. This localizes delay without identifying the underlying classifier or scheduling cause. The 800 Wi-Fi batches had median 104 ms, p95 233 ms, p99 715 ms and maximum 937 ms round trip. No playout gap was reported.

The instrumented voice task reported a stack high-water mark of 20 via uxTaskGetStackHighWaterMark. Treat this as a separate risk before a live test. The additional instrumentation and stack layout differ from regular firmware. No stack overflow was observed. No evidence connects this to the first delayed interruption.
