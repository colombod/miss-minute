# Miss Minute

Miss Minute is a voice badge for the **Waveshare ESP32-S3-Touch-LCD-1.85B**. Ask a question, interrupt an answer, or send a request to a named agent. With Constellation, an authorized agent can also ask you a question through the badge.

**0.8.0-rc1 · Draft for review.** This branch adds Constellation support. The [published 0.7.13 release](https://github.com/colombod/miss-minute/releases/tag/v0.7.13) has a narrower set of features.

[Start using the badge](docs/installation.md) · [Architecture](docs/architecture.md) · [Connect agents](constellation/README.md) · [Test results](QUALIFICATION.md)

![Clock face states](preview/expressions.png)

## Try a conversation

Hold the clock face until the listening bars appear, release and speak. Say “Count from one to twenty, one number per second.” While the badge is talking, ask “Stop. What is two plus two?” After the answer, say “Resume counting where you left off.”

In the [wearer test](qualification/Acceptance.md), seven was the last number heard. Miss Minute answered “four” and continued from eight through twenty. The answer belongs to its own turn, so it leaves the count in place. [How interruption works](docs/voice-interruption.md)

## How Constellation fits

```mermaid
flowchart LR
  subgraph Cloud[Vercel]
    G[Metered voice gateway]
    E[Eve profile]
    Q[Event queue]
    G <-->|Signed request and stream| E
    G <--> Q
  end
  B((Badge)) <-->|Wi-Fi and TLS| G
  subgraph Home[Private server]
    O[Observatory] -->|Inspect and ACP| I[Miss Minute Instance]
    I --> A[Python ACP engine]
    W[Private worker] -->|Bound ACP sessions| P[Approved agents]
  end
  A -->|Profile grant| G
  G -->|Confirmed jobs via Tailscale| W
  W -->|Claim and return reply over HTTPS| G
  P <-->|Publish and retrieve via HTTP MCP| Q
```

The badge talks to the metered voice gateway over Wi-Fi. Observatory connects to a Miss Minute Instance. When you pair the two, the Instance and the badge can recall the same preferences through Eve. Ordinary voice works even when the private worker is offline.

| What you want | What to do | What happens next |
| --- | --- | --- |
| Ask another agent for help | Say “Ask Envy to review the setup flow.” Check the name and message, then say “Confirm send.” | The worker routes the request to Envy’s bound session. Ask “Agent status” to check the result. |
| Hear a notice | Leave the paired badge idle in Wi-Fi Live mode. | The badge plays the notice and keeps the microphone closed. |
| Answer a question | After playback, hold and release the face. Say “Reply to Flask, tomorrow morning.” Check the readback and say “Confirm reply.” | Flask can retrieve the answer to that question. A reply grants no additional tool permissions. |

Incoming speech requires an authorized publisher. **Auto mic** is a separate opt-in for questions and resets at reboot. If the listening bars do not appear, use the face control. [Controls, time limits and recovery](constellation/README.md#wearing-the-badge)

## Find your way around

- [Build and configure the services](docs/installation.md#reproduce-the-build) and [check usage](docs/costs.md). Live model calls can incur charges.
- [Follow a turn through the system](docs/architecture.md), including the [badge audio hardware](docs/firmware.md) and [counting logic](docs/paced-counting.md).
- [Install the Instance and enable agents](constellation/README.md). Check [what the review build demonstrated](docs/constellation-results.md) before relying on hands-free replies.
