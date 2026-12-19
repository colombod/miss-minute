# Where the conversation lives

![Wi-Fi Live architecture showing the badge, Vercel, OpenAI and the separate Wrath session](architecture.svg)

[Editable vector diagram](architecture.svg) · [Agent framework comparison](agent-options.md)

In Wi-Fi Live mode the badge only needs internet access and its paired Vercel address and token. It handles touch, animation, microphones and speaker playback. The Mac can be off. If the home server goes offline, ordinary voice chat can continue.

[Full-duplex audio design](duplex.md) covers the hardware reference, core assignments, playback acknowledgements and tests. The badge performs echo cancellation. A confirmed interruption keeps the badge connected to Vercel while Vercel replaces the upstream voice session. Exact model state does not transfer.

## What survives a reconnect

| Location | State | Lifetime |
| --- | --- | --- |
| ESP32-S3 | Wi-Fi profiles, Vercel URL and signed workspace token | Saved in flash. Audio buffers are temporary. |
| Vercel voice function | Speech confirmation, audio queues, interruption handling and the signed eve client | Current connection |
| OpenAI GPT-Live 1.1 | Active model conversation | New session on reconnect, tap or confirmed fd1 interruption |
| Vercel eve and GPT-6 Luna | A fresh agent session per delegated lookup, with a principal-scoped profile in its own private Blob store | Explicitly saved preferences can survive reconnects and deployments |
| Gateway private Blob | Up to eight recent text pairs per workspace | A short excerpt of the newest four pairs can be restored for up to 24 hours of inactivity. Expiry limits replay and does not guarantee deletion. |
| Private Vercel Blob | Separate Wrath mailbox with one current job per workspace | Draft for 2 minutes, queued for up to 10 minutes, completed reply available for 24 hours |
| Constellation on `amplifier-srv-01` | Wrath conversation and its saved ACP session ID for that workspace | Resumes independently of voice history |

The [firmware](../firmware/main/gateway.hpp) exchanges 20 ms frames through [the authenticated voice socket](../backend/api/voice.ts). The [session controller](../backend/lib/live.mjs) restores text from [the workspace store](../backend/api/turn.ts). It requests a save after a reply finishes and the playback queue is estimated to have drained. A tap or detected speech can cut off playback before that point. A failed save can also leave the newest exchange missing on reconnect.

The [eve service](../eve/README.md) receives a short-lived signed workspace identity and the transcribed request when the voice agent delegates. It has no Wrath, Tailscale or badge credential. Its [profile instructions](../eve/agent/instructions.md) are versioned separately from [the voice adapter](../backend/lib/live.mjs). A tap starts a clean voice connection. The [turn controller](../backend/lib/live-turn.mjs) discards stale results without claiming a previously requested write was undone.

## What Wrath receives

The [command parser](../backend/lib/wrath.ts) acts on the current spoken transcript. For example, “Ask Wrath to suggest a name” creates a draft. “Confirm send” queues the message. The [Vercel tunnel](../backend/api/tunnel.go) opens an ephemeral Tailscale connection to the home worker and sends the approved text, job ID and timestamp. Include any background Wrath needs in that message. Wrath receives neither microphone audio nor the full voice conversation.

The [home worker](../scripts/wrath.py) claims the job over authenticated HTTPS at [`/api/wrath`](../backend/api/wrath.ts), opens or resumes Wrath via the Agent Client Protocol (ACP), then posts the result back to that endpoint. Say “Agent status” to hear it. The worker requests a short conversational answer and declines interactive tool approvals. Interrupting the voice cannot stop a job already claimed by Wrath.

See [live voice](live.md) for the optional USB development path and [handoff setup](constellation.md) for installation and verification.
