# A personal agent for Miss Minute

**Decision brief • 14 December 2026 • Proposed design**

Keep the Wi-Fi badge and Vercel gateway. Prototype a durable Miss Minute agent with **Vercel eve**. Test **GPT-Live 1.1** against the existing Realtime mini voice on the same hardware. The most useful first tool is a read-only answer to “What are we waiting for?” It tests personal context, real job state, interruptions and reconnects without sending anything.

[Current architecture](architecture.md) · [Interactive cost calculator](voice-costs.html) · [Existing handoff protocol](constellation.md)

## What should change for the person wearing it

> **You** — Ask Wrath which of the three options fits the travel budget.
>
> **Miss Minute** — I’ll send the options and the €400 limit. Shall I send it?
>
> **You** — Wait, exclude hotels and make that €350.
>
> **Miss Minute** — Revised to €350 excluding hotels. Confirm send?
>
> **You** — Confirm send.

Later, on another Wi-Fi network or after a reboot, “What are we waiting for?” should produce an answer like “Wrath picked up the travel comparison six minutes ago. We’re waiting for a recommendation under €350 excluding hotels.” If no pickup was recorded, say so. If the task is done, give the result and offer to read the details. This is a target interaction. The installed worker currently asks for conversational advice only.

## Two independent choices

The [current bridge](../backend/api/voice.ts) already creates a real [OpenAI Agents SDK session](../backend/lib/conversation.mjs). It uses `gpt-realtime-2.1-mini` with transcription, server voice activity detection, echo filtering and a manual response trigger. It waits for the transcript to check commands before starting a reply. This adds a dependency on transcription completion. The [checkpoint](../backend/api/turn.ts) replays up to eight completed text pairs after a reconnect, subject to a 24-hour inactivity limit.

The microphone is live during playback. Echo, speaker volume, network jitter and roughly 200 ms of in-flight audio can all affect how quickly an interruption feels effective. A smarter backend alone will not solve those issues. The user can tap to flush audio. Cancelling an accepted job requires a separate worker protocol and acknowledgment.

### What runs where

```mermaid
flowchart TB
  B["ESP32-S3 • microphone, touch and playback"]
  subgraph V["Vercel"]
    G["Existing authenticated voice gateway • echo and playback"]
    A["Proposed eve agent • one identity per workspace"]
    M["Private user memory and named conversations"]
    J["Task records • agent, request, revision, receipt, outcome"]
    T["Existing signed tunnel and worker API"]
  end
  O["OpenAI • Realtime mini or GPT-Live 1.1"]
  W["amplifier-srv-01 • Constellation worker and Wrath"]
  B <-->|20 ms PCM frames over WSS| G
  G <-->|audio and events| O
  G <-->|tools or client delegation| A
  A <--> M
  A <--> J
  J -->|only after confirmation| T
  T -->|Tailscale| W
  W -->|authenticated HTTPS claim and result| T
  T --> J
```

This design keeps ordinary speech available when the home server is offline. The voice connection can end while the agent waits. The current [firmware](../firmware/main/live.inc) caps a conversation at three minutes and the [Vercel function](../backend/vercel.json) at 200 seconds. [WebSocket connections on Vercel](https://vercel.com/docs/functions/websockets) are bounded by function duration and may reconnect to another instance. Save state outside the connection. Keep model work and database calls out of the 20 ms audio loop.

### Voice choices

| Voice layer | What it offers | Implications for this badge |
| --- | --- | --- |
| [OpenAI Realtime Agents JS](https://openai.github.io/openai-agents-js/guides/voice-agents/build/) | Already running. Use SDK tools for structured lookups and drafts. The model can be interrupted. | Lowest migration risk. Playback discard and the acoustic test remain ours. Measure the effect of waiting for a complete transcript. |
| [GPT-Live 1.1](https://developers.openai.com/api/docs/models/gpt-live-1.1) | Listens while speaking. [Client delegation](https://developers.openai.com/api/docs/guides/live-delegation) lets our service run the backend and report progress while the conversation continues. | Best candidate for conversational steering. A new gateway adapter is required. [Live WebSockets](https://developers.openai.com/api/docs/guides/voice-websockets) support the badge’s 24 kHz mono PCM16. OpenAI recommends WebRTC. Keep the ESP32 protocol stable during the initial test. |
| [LiveKit Agents](https://docs.livekit.io/agents/logic/turns/) | Turn handling, media infrastructure and [asynchronous tools](https://docs.livekit.io/agents/logic/tools/async/). | Strong option if interruptions still fail. The existing LiveKit audio processor is just a filter. A full agent requires a media integration and worker. Check adaptive interruption support for the exact pipeline and language. |
| [Pipecat](https://docs.pipecat.ai/pipecat/fundamentals/interruptions) | Explicit pipeline and interruption control with [function calling](https://docs.pipecat.ai/pipecat/learn/function-calling). | Useful for changing speech and model providers separately. Adds a Python voice service and transport integration. |
| [ElevenAgents](https://elevenlabs.io/docs/eleven-agents/overview) | Managed voice agent and configuration. | Useful if managed voice design matters most. Revalidate the badge transport and Vercel authentication. External records and handoff confirmation are still necessary. |

OpenAI also [lists LiveKit and Pipecat integrations](https://developers.openai.com/api/docs/guides/live-partner-integrations). They can be used with GPT-Live, subject to plugin compatibility. No comparative on-device benchmark has established a winner. Dot and Muse are experience references. Their internal architecture was not assumed.

### Agent choices on Vercel

| Runtime | Fit |
| --- | --- |
| **[eve](https://eve.dev/docs/getting-started)** | Best match for Markdown instructions, durable sessions, tools and [scoped memory](https://eve.dev/docs/memory). The [built-in file provider](https://vercel.com/changelog/persistent-memory-for-eve-agents) uses private Blob on Vercel. Put it behind the voice gateway. The current Node 24 project and eve’s documented Node 26 setup justify an isolated test project before any migration. |
| [Vercel AI SDK ToolLoopAgent](https://ai-sdk.dev/docs/agents/building-agents) | Smaller reusable agent loop. Good for a few tools, but we would still choose and integrate storage, jobs and resumption. |
| [Mastra](https://mastra.ai/docs/memory/working-memory) | Strong alternative for structured user profiles, conversation threads and [observational memory](https://mastra.ai/docs/memory/observational-memory). Evaluate if recall across many conversations becomes the main need. Adds storage and possibly extra summarization calls. |
| Existing OpenAI agent plus tools | Smallest experiment. Add a read-only status tool, keep confirmation in code, and persist the work records separately. Useful as the baseline against eve. |

Neither voice choice requires sending every utterance through two language models. Keep short exchanges in the voice session. Delegate retrieval, updates and decisions requiring tools. On a correction, discard outdated results by revision. [GPT-Live session controls](https://developers.openai.com/api/docs/guides/live-conversations) and backend job cancellation have different effects.

## Memory and work records

| Information | Proposed source of truth | Example |
| --- | --- | --- |
| Personality and operating rules | Owner-controlled SOUL.md and AGENTS.md composed into eve’s agent/instructions.md | Warm, brief, switch languages with the user |
| User preferences and memory | Private memory scoped by the signed workspace identity | “I prefer train travel.” Save explicit requests and allow correction, review and forgetting. |
| Conversations | Named private sessions linked to the workspace | Travel and firmware conversations can resume separately. |
| Goals and tasks | Structured records with IDs, state, next action, timestamps and optional deadlines | “Choose a weekend trip” depends on a comparison. |
| Delegated work | One durable job per confirmed request | Wrath, expected result, approved context, revision, pickup receipt, last update and result |

The suggested filenames are a user-facing convention. eve does not automatically load arbitrary Markdown filenames. Bind the verified workspace to an authenticated principal. A badge token identifies a workspace, not a particular speaker. Carry that scope into background jobs explicitly. No shared fallback for anonymous callers. Keep private user data out of Git. Treat agent replies and saved notes as data. Apply permissions and confirmation in code.

An illustrative job after a correction could look like this.

```json
{
  "jobId": "trip-42", "revision": 2, "agent": "Wrath",
  "conversation": "weekend", "goal": "choose-trip",
  "expected": "Pick an option under EUR 350 excluding hotels",
  "phase": "claimed", "confirmedRevision": 2,
  "claimedAt": "2026-12-14T09:00:00Z",
  "nextAction": "Wait for a recommendation", "result": null
}
```

Use a unique job and revision for each dispatch. Show a draft as awaiting the user, a queued job as awaiting pickup, and a claimed job as awaiting a reply. A missing acknowledgment means delivery is uncertain. Check the existing job before retrying. Never infer progress from elapsed time. The [current mailbox](../backend/lib/wrath.ts) holds one job, clears the request on completion and treats old claims as uncertain. Keep a short approved summary alongside the result in the new design. The [worker](../scripts/wrath.py) currently limits its ACP subprocess to 85 seconds. True long-running work requires durable worker job IDs, status checks and a resume or cancel mechanism.

## Monthly budget

USD for one badge, 30 days, before taxes, existing subscription fees and credits. All numbers are planning estimates, not measured bills.

| Daily connection | Current model and relay | Realtime mini + agent | GPT-Live 1.1 + agent |
| --- | ---: | ---: | ---: |
| 5 min | $3.40 | $3.53 | $7.91 |
| 15 min | $10.19 | $10.60 | $23.73 |
| 60 min | $40.78 | $42.40 | $94.92 |

The [calculator](voice-costs.html) allows different assumptions. A voice minute is a connected minute. At 15 minutes daily the monthly budget covers 450 minutes.

- [Realtime mini](https://developers.openai.com/api/docs/models/gpt-realtime-2.1-mini) costs $10 per million input audio tokens and $20 for output. [OpenAI’s token guidance](https://developers.openai.com/api/docs/guides/voice-latency-cost?voice-api=realtime) implies $0.006 per user speech minute and $0.024 per assistant speech minute. Assume 30% user speech, 40% assistant speech, three responses per minute and per response 1,500 uncached text input tokens, 100 text output and 1,000 cached audio tokens. This yields about $7.07 monthly before transcription. History reuse, actual output and cache misses can change this substantially.
- [Realtime Whisper](https://developers.openai.com/api/docs/models/gpt-realtime-whisper) costs $0.017 per transcribed minute. At 135 minutes that adds about $2.30. At 450 minutes it would add $7.65 and raise the Realtime-plus-agent estimate to $15.95. Record actual transcription usage to narrow this sensitivity.
- [GPT-Live 1.1](https://developers.openai.com/api/docs/models/gpt-live-1.1) costs $0.05 per active minute, or $22.50 per month in this scenario, plus backend work. The lower standby rate applies only to paused WebRTC sessions. The WebSocket estimate covers silence and assumes no separate transcription service. Close idle sessions.
- For either proposed agent, 225 backend calls a month at 1,500 input and 150 output tokens per call cost about $0.41 using [GPT-5.4 mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini). Each additional 1,000 such calls adds $1.80. Agent loops, memory maintenance and tool retries can generate several calls per request.
- Vercel relay allowance is $0.11 per connected hour, around $0.83 monthly here. Two 24 kHz 16-bit streams move 5.76 MB per minute, or 2.59 GB before protocol overhead. Illustratively, 2 GB at $0.0106 per GB-hour plus 10% active CPU at $0.128 per CPU-hour plus 0.346 GB/hour at both $0.15 and $0.06 per GB comes to about $0.107/hour. [Compute](https://vercel.com/pricing), [network](https://vercel.com/docs/manage-cdn-usage), [Blob](https://vercel.com/docs/vercel-blob/usage-and-pricing) and [workflow](https://vercel.com/docs/workflows/pricing) charges vary with region, plan, credits and activity. An existing subscription may absorb this. A new Pro subscription starts at $20/month with included usage credit, so avoid double-counting. Storage, workflow retention, Wrath model use, home electricity, mobile data and other tools are excluded.
- Other platforms charge differently. [LiveKit Cloud](https://livekit.com/pricing) lists 1,000 agent minutes in its free plan and 5,000 on $50/month Ship, with model and transport allowances to check separately. [Pipecat Cloud](https://www.daily.co/pricing/pipecat-cloud/) lists $0.01/min active hosting on agent-1x, or $4.50 for 450 minutes before providers and transport. [ElevenAgents](https://elevenlabs.io/pricing/agents) lists 275 minutes on Creator at $22/month. If overage is enabled at $0.08/min, 450 minutes works out to $36 before LLM and other charges. These are platform examples, not equivalent full-stack quotes.

## A decision test before rollout

Use one separate workspace and synthetic data. Keep the badge firmware, speaker volume, room and Wi-Fi fixed. Test both voice paths with the same agent. Measure first audible reply, time from an interruption to silence, missed corrections, noise-triggered stops, and cost per completed task. Repeat in English and Italian, including a mobile hotspot. Record usage totals and timing without storing raw audio by default.

Test a draft interrupted before confirmation, a correction after pickup, a reboot with a pending job, duplicate callbacks, a stale reply, a second workspace, and a home server outage. Require zero unauthorized sends and zero cross-workspace reads. Choose GPT-Live if the on-device improvement justifies roughly $13 extra per month at 15 minutes per day. Otherwise keep Realtime mini and use the same persistent agent.

**Evidence boundary.** Repository review at 634151f, production configuration and home worker checks, a 28-source deep-research run and separate first-party documentation checks. The local OpenAI project listed both candidate voice models. Model discovery does not verify a Live session on Vercel. No new agent, voice model or memory behavior was deployed for this comparison.
