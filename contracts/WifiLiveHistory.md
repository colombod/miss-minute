# GPT Live Wi-Fi qualification, 18 December 2026

**Failed.** One physical badge call with five prerecorded acoustic prompts, Mac speakers at 88%, badge volume 80, using the [production deployment](https://vercel.com/wintermute-team/miss-minute-agent/CW73DqAjcx3Xfzu58rF4Ry9ZL9rE). The diagnostic header selected GPT Live 1.1 with external actions disabled. Vercel logged four upstream session starts in that call, including three replacements. [Measurements and hashes](evidence/wifi-live-history.json)

| Observation | Result |
|---|---|
| First question during five | Muted after 210.625 ms. Speaker drive had already fallen below the quiet threshold, so the electrical stop is unverified. |
| Two plus two | Four. Playback resumed at six. |
| Second question during eleven | Muted after 1,122 ms. The 300 ms limit failed. |
| Days in a week | Seven. Playback resumed at twelve. |
| Final passage | Counted through 24. A third, unprompted interruption prevented completion. |

The codec reference was captured on the badge alongside the microphone. Local transcription and direct review of the answer clips and last three numbers confirmed the output. The relay's resume checkpoints and generated first numbers were 6 and 12. Its final cut estimate was 25. No prompt followed the last resume request at 39.388 s. The badge blocked reply 5 around 60.60 s, before the relay acknowledged the third cut at 60.72 s. This places the unexpected decision on the device. Raw microphone audio was discarded after correlation, so echo and ambient noise cannot be separated retrospectively.

The 3,313 frames had zero reported loss and zero AFE gaps. The same detector code and weights matched all 37,003 archived decisions. The [simulator result](WifiHistory.md) covered continuous speech. This run exposed a failure during paced counting with pauses. The controlled call used a meter build with the same detector as the release. No second call or threshold changes were made.
