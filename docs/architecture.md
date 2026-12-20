# How Miss Minute connects to Constellation

[Start here](../README.md#how-constellation-fits) · [Operator guide](../constellation/README.md) · [Evidence](constellation-results.md)

A conversation can begin at the badge, in Observatory, or with another agent. The gateway owns the badge connection and meters use. The private worker is involved only when a confirmed request needs to reach a named agent.

## A voice turn on the badge

The [badge](../firmware/main/main.cpp) handles touch, sound and the display. During Wi-Fi Live it sends microphone audio to the [gateway](../backend/) over a paired connection. The gateway streams model audio back. The badge can mute the current reply locally while the gateway checks for speech. If the interruption is confirmed, the gateway replaces the upstream voice session and discards stale output.

The gateway tracks [playback receipts](../backend/lib/count-progress.mjs) to decide where to continue a count. A queued word may never reach the speaker. If the checkpoint is uncertain, the badge can ask which number you heard last. See [the audio path](voice-interruption.md).

## One profile, separate conversations

Observatory is the operator interface. It attaches to a Miss Minute **Instance** using the Agent Client Protocol (ACP). The [Python agent](../constellation/agent.py) uses a scoped grant to reach the gateway. The gateway signs requests to [Eve](../eve/README.md), which maintains profile memory for the paired identity.

For example, save a non-sensitive preference in Observatory, then ask for it in a fresh badge conversation. Pairing lets the two clients recall that preference. Each ACP conversation retains its own session ID. Clearing a voice transcript leaves profile memory and agent jobs intact.

## A request from the wearer

```mermaid
sequenceDiagram
    participant B as Badge
    participant G as Gateway
    participant W as Private worker
    participant A as Named agent
    B->>G: Ask Envy to review the setup
    G-->>B: Read back recipient and draft
    B->>G: Confirm send
    G->>G: Queue one job for this workspace
    G->>W: Deliver confirmed envelope
    W->>G: Claim job using ID and text digest
    G-->>W: Claim accepted
    W->>A: Send text to bound ACP session
    A-->>W: Return reply
    W->>G: Finish claimed job
    B->>G: Poll while idle
    G-->>B: Play reply
    B->>G: Acknowledge playback
```

The [mailbox](../backend/lib/wrath.ts) separates a draft, a queued request, a claim and a finished reply. Only enabled recipients can receive work. The direct route uses Tailscale. The optional [SSH forwarder](../constellation/README.md#use-an-existing-tailscale-ssh-connection) collects confirmed jobs on a trusted host and delivers them to the same worker. The badge needs neither a tailnet identity nor an SSH key.

If the worker is down, a request can stay queued while the badge answers ordinary questions. Check **Agent status** before sending again. After pickup, cancellation cannot undo the agent’s work. A lost receipt requires checking the original session.

## A question from an agent

An authorized publisher uses [HTTP MCP](../backend/lib/events.ts) to submit a notice or question. The badge polls while idle, plays the item and acknowledges completed playback. Interrupting playback leaves the item pending. Quiet hours, Settings, an active call or a lost connection can delay delivery.

A notice ends there. A question can open a 30-second listening window only when Auto mic is enabled and acknowledgement succeeds promptly. The wearer can also start manually within two minutes of acknowledged playback. The gateway binds the answer to the current question and reads it back. **Confirm reply** makes the answer available to the original publisher using its event key. **Cancel reply** discards the draft.

For Wi-Fi Live answers, the [gateway](../backend/lib/live.mjs) requests a separate, metered reading of the sender, answer and confirmation prompt. It checks the returned transcript against that line before sending audio. It also checks for non-silent audio and waits for playback receipts. An interrupted or incomplete readback cannot authorize a reply. This checks the provider transcript and the device’s playback progress. Only the wearer can judge what was audible in the room.

The publisher’s existing approval rules still apply. The private worker is outside this path. [Results and known limitations](constellation-results.md) cover both a physical microphone recovery and a single automatic call with synthetic input.
