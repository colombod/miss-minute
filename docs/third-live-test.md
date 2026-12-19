# Controlled GPT Live test on 0.7.13

> [Reference timing correction](../experiments/overlap-audit/README.md) found that speaker drive was already low before the mute command. The logged mute latency does not establish a causal speaker stop.

16 December 2026 · **Failed the exact endpoint check** · [Measurements](../contracts/evidence/live-0.7.13/third.json)

One authenticated Wi-Fi conversation ran for 107.117 seconds on boot `e3e580ad` at volume 80. The Mac played five prerecorded prompts at its existing volume of 88. The badge used its physical microphone and speaker. USB provided control and telemetry. Lab mode bypassed memory and agent actions. Production deployment `dpl_AzGvSsxX85EaVvxVAwEhqZdxD7c7` matched all 38 source hashes. The changed files were lib/live.mjs and lib/voice-policy.mjs.

| Question over playback | Local mute | Cut received | Spoken answer | Before and after |
|---|---|---|---|---|
| Two plus two | 385 ms | 565 ms | Four | 6 → 7 |
| Days in a week | 184 ms | 604 ms | Seven | 11 → 12 |

Prompt onset came from independent microphone correlation. Mutes and cuts use the 20 ms frame clock. The speaker reference was active at both onsets and fell below the low threshold by the mute frame. Natural pauses between numbers affect acoustic timing. The first mute exceeded 300 ms. There were no additional mutes or cuts, no reported microphone queue losses, front-end underruns or playout gaps. These observations apply to this run only.

Vercel logged three GPT Live 1.1 ready events within the one conversation. Both replacement queues drained. Each session logged recognized speech and accepted audio. The requested and generated checkpoints agreed at 7 and 12. The harness closed after final silence. Vercel logged 1006 at 5,352 frames and the badge recorded 5,353. The one-frame difference occurred in the final accounting. Its cause is unverified.

Local Whisper transcription of selected playback found 1–6, 7–11, and 12–51. Separate small and base models agreed on the isolated answers and final two numbers. The 50 and 51 windows had 32 and 56 credited output frames respectively, with active speaker reference. Counting slowed relative to the requested one number per second. The backend supplies a target in the resume instruction when available. It does not enforce that endpoint on audio output. There was no second call.

Meter image SHA-256 `87c75c4d22680dcf49a5f8aed6a8db40638596d9f747a0f68243eb0ed3e127c3`.

Regular 0.7.13 SHA-256 `8ba10a773baa51c6d62e3230b0951c771152e4f43168f0094f4ddd6c95a0e379` passed readback. All other flash regions matched. Boot `67bfc426` reported NET 1 1 1, STATUS 1 1 0 and volume 80, with unchanged boot ID.
