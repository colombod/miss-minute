# Active playback interruption qualification

**Gate open.** One 48-second ESP32-S3 Wi-Fi trial on 18 December 2026 used the exact [previous image and simulated relay](WifiPauses.md). [Recorded timing and decisions](evidence/wifi-active.json) include 200 ms of pre-onset electrical drive and the 20 ms classifier windows. The Mac supplied five acoustic prompts. The badge used volume 80 and connected directly to the authenticated Vercel simulator. No paid model calls, firmware changes, detector changes or repeat trials.

Only prompt scheduling changed. For the first correction, the host waited 47 frames after observing sequence 551 and launched the prompt at the next three-frame telemetry boundary. For the second it launched on the batch containing sequence 1676. The prior run indicated about 200 ms of acoustic startup delay. Correlation with the badge microphone determined the actual onsets.

| Elapsed from microphone onset | First | Second |
|---|---:|---:|
| Incoming speech onset on badge clock | 12,819.5 ms | 34,354.75 ms |
| Capture of accepted frame | 200.5 ms | 285.25 ms |
| Decision available | 210.5 ms | 285.25 ms |
| Local mute | 230.5 ms | 295.25 ms |
| Sustained electrical stop upper bound | 240.5 ms | Already quiet before mute |
| Relay cut observed on badge | 360.5 ms | 425.25 ms |

Both prompts began with speaker drive above the original scoring thresholds. Only the first met the full rule. The reference fell from 37 to 8 at the mute boundary against a limit of 8.32, remaining low for 100 ms and through relay acknowledgement. Seven had already earned all voiced receipts, so the trace alone cannot separate the mute from the natural end of the word. The electrical envelope does not measure sound pressure.

For the second, the first three consecutive positive frames completed at 34,580 ms. The frozen echo guard vetoed decisions at capture times 34,580, 34,600 and 34,620 ms, then accepted at 34,640 ms. Drive dropped below the 36.24 limit at 34,600 ms and was zero immediately before mute. The 295.25 ms mute therefore earns no active-stop credit. The next number was cancelled. The later relay acknowledgement was outside the local mute path.

Both intended cuts occurred without extra cuts, dropped classifier frames or reconnects. All five prompts matched. Four played, counting resumed at eight, and the badge answered seven days and green. Remaining voice stack was 14,320 bytes.

Run `python3 scripts/check_active_stops.py` to recompute the electrical transitions and enforce the two-stop requirement. This evidence intentionally produces a failing gate on the second window. A future qualification should use continuous speech with at least 300 ms of known voiced content remaining at each onset, so natural word endings cannot satisfy or obscure the measurement.

The original application was restored and verified by readback. Protected flash ranges were unchanged and the badge responded after reboot at its original volume of 100.
