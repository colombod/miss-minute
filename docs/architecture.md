# Where the conversation lives

![Wi-Fi Live architecture showing the badge, Vercel, OpenAI and the separate Wrath session](architecture.svg)

[Editable vector diagram](architecture.svg) · [PNG](architecture.png) · [Voice detection and interruption](voice-interruption.md) · [Agent framework comparison](agent-options.md)

In Wi-Fi Live mode the badge only needs internet access and its paired Vercel address and token. It handles touch, animation, microphones and speaker playback. The Mac can be off. If the home server goes offline, ordinary voice chat can continue.

[Full-duplex audio design](duplex.md) covers the hardware reference, core assignments, playback acknowledgements and tests. The badge performs echo cancellation. A confirmed interruption keeps the badge connected to Vercel while Vercel replaces the upstream voice session. Exact model state does not transfer.

## December 19 delivery changes

The diagram shows the main Wi-Fi route. On the 0.7.13 gateway, signed workspace verification precedes admission. [Budget control](costs.md) reserves in private Blob before opening the first provider socket, prices each connection independently and retains uncertain usage. A profile lookup uses a second admission at the configured production inbox endpoint. Staged lab calls disable external actions and profile delegation. The fixed-input fixture supplies computer speech directly. The separate acoustic diagnostic transmits the live badge microphone only during five prompt windows and sends silence between them. Both evaluate interruptions locally. Normal firmware sends microphone-derived frames.

For [paced counts](paced-counting.md), an English command selects a server-side vocabulary. A confirmed cut discards the old audio and starts a fresh Live socket with buffered input. Speaker receipts determine the last completed word. The capture worker uses the speaker reference to distinguish the start of physical output from an earlier TX selection. A fresh reply ID cannot own a silent pre-roll frame. Subsequent pauses retain their owner.

For a recognized interruption with no audible reply, the [recovery path](live.md#silent-replacement-recovery) can make a short, text-only request to Realtime Mini. The request starts after one second of silence following handoff drain and turn sealing. Only the current turn can play the result. A new turn invalidates a late answer. The microphone stays available. After four seconds without usable speech and once any recovery finishes, the badge can ask for a repeat. A repeat notice fails answer acceptance.

One-turn voice streams through Realtime Mini with separate Whisper transcription. [Spoken notifications](../backend/api/inbox.ts) send text to Realtime Mini and retain the queued item until the badge acknowledges playback. Earlier binary synthesis omitted token counts. The optional [USB bridge](live.md) uses the same metered voice socket with fixed buffering. The gateway rejects client-secret creation. The normal Wi-Fi badge requires no Mac.

For an inbox acknowledgement, POST the key returned by GET in `X-Minute-Ack`. The gateway returns 204 when the earliest ready item closes or a retained closed key is replayed. A malformed key returns 400. A valid unknown or out-of-order key returns 409 and leaves the queue intact. The gateway retains the last 128 closed keys. A rejected acknowledgement never starts a profile request. An interrupted or incomplete playback leaves the reply pending.

## What survives a reconnect

| Location | State | Lifetime |
| --- | --- | --- |
| ESP32-S3 | Wi-Fi profiles, Vercel URL and signed workspace token | Saved in flash. Audio buffers are temporary. |
| Gateway private Blob | Global reservation, per-request usage and per-workspace totals | Persistent across gateway restarts and deployments sharing the store |
| Firmware inbox | Current audio and pending acknowledgement | RAM only. Unacknowledged items remain eligible on the gateway until expiry |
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

## Release and recovery boundaries

The gateway and Eve are separate deployments. Each production alias can move back to its previous immutable deployment without rebuilding. Keep their existing private stores and paired identity material. A rollback must preserve the metering ledger, user preferences and unacknowledged jobs.

For an upgrade, capture both projects' domain assignments and verify the source trees behind the unaliased stages. Exercise the signed check-only socket and the physical conversation before promotion. Use a disposable principal to save a random synthetic preference through the protected gateway. Promote Eve, verify its health and anonymous rejection, then promote the gateway. Check paired and unpaired requests, read back the same preference in a new session without supplying its value, and compare the usage ledger. Only then install the verified app image. A failed service check calls for restoring the original aliases. Reverse an app upgrade with the verified previous image and installation receipt. Inspect an incomplete write before taking another action.

A normal startup check uses the paired Wi-Fi connection and the badge's own polling loop. A serial console can observe status and trigger a silent connectivity check. It does not forward voice, supply network credentials or implement the cloud service.
