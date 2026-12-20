# Constellation review evidence

[Operator guide and architecture](../constellation/README.md) · [Installed 0.7.13 release](delivery.md) · [Sanitized records](../qualification/results/constellation/)

**Review build 0.8.0-rc1, December 19–20, 2026 UTC.** These trials used a separate Miss Minute test Instance, disposable profile, protected unaliased gateway deployments and the physical 1.85B badge on its existing away-from-home Wi-Fi. They did not promote a release or install new policies on the other agents.

## Hear the badge

The clips are 24 kHz mono WAV files. For inbox playback the fixture copied the exact PCM buffer after successful codec writes and closure. For live calls it captured the submitted speaker frames, omitting idle time. These files contain synthetic test content only. They establish what was written to the audio path. They cannot establish acoustic loudness or how a wearer heard the speaker.

| Check | Audio | Corroboration |
| --- | --- | --- |
| M2 profile continuity | [Silver maple](../qualification/results/constellation/theme.wav) | The spoken question omitted the answer. The same value appeared in Observatory. |
| M3 named agents | [Wrath’s reply](../qualification/results/constellation/wrath.wav) · [Flask draft and queue receipt](../qualification/results/constellation/flask-draft.wav) | The test host checked the named readback before playing “Confirm send” to the badge. |
| M4 unavailable forwarder | [Seven plus eight](../qualification/results/constellation/offline-math.wav) · [Flask’s recovered reply](../qualification/results/constellation/flask-reply.wav) | The same request was pending on both sides of the calculation. The badge boot ID stayed unchanged. |
| M5 Envy conversation | [Notice](../qualification/results/constellation/notice.wav) · [Question](../qualification/results/constellation/question.wav) · [Reply readback and confirmation result](../qualification/results/constellation/reply.wav) | Envy retrieved the answer through its original ACP session. The successful reply used a manual re-open during the same question’s two-minute lifetime. |

## M1 and M2 · Observatory, sessions and Eve

Observatory 0.12.6 inspected the pinned loopback Instance 0.22.23 and negotiated ACP with the Miss Minute Eve backend. Two initial metered requests saved and recalled a synthetic theme across restart for $0.003139. The separate test registration uses scoped observe and ACP credentials.

For the shared profile trial the **Miss Minute (test)** backend temporarily targeted the protected gateway with a profile-only grant. Its original credential file stayed in place. The badge received the matching disposable wearable grant in RAM. The gateway used the configured hosted Eve service with the synthetic principal. The private server kept the same installation, endpoint and database.

Observatory saved “silver maple.” After an Instance restart, the existing connection reported an uncertain turn. Inspection found no receipt and the database showed no new turn. After acknowledging the uncertainty, a fresh question in that same conversation returned the saved value. A different principal had no saved theme. The badge then asked “What is my saved clock theme?” and spoke the correct answer. The original engine was restored and re-probed. Loading one scope’s session under the other scope produced `Unknown session` in both directions. [Session and agent records](../qualification/results/constellation/agents.json)

## M3 and M4 · Travel and private delegation

The tagged push attempt on the isolated port **18444** reached the tailnet but could not dial its private listener. The unclaimed request became `unknown`. It was never replayed. The existing production listener on 18443, access rules, routes and Wi-Fi were left alone. There is no live qualification here of additional recipients over the original push transport.

The successful route used the [opt-in SSH forwarder](../constellation/README.md#use-an-existing-tailscale-ssh-connection). It verified the server's Tailscale identity and existing SSH host key. The server independently claimed each envelope against the authenticated gateway, selected the recipient from the claim and used that agent's real ACP session. Wrath returned “teal meadow” after a test client submitted and confirmed the draft. Flask returned “purple kite” after a physical voice handoff. The signed worker endpoint denied the wearable and profile roles. A second claim of the completed Flask job returned HTTP 204 with no work.

To simulate a home-side outage, the test forwarder stayed offline with no isolated listener. The Flask request remained queued at 00:05:34 and 00:06:07 UTC. Between those observations, the badge answered “Fifteen.” On restoring the forwarder, Flask claimed the original job once. Three unsuccessful audio fetches preceded playback and a successful acknowledgment at 00:08:13. No resend or reboot was required. The exercise did not bring down the home server or switch the access point. [Handoff receipts](../qualification/results/constellation/handoffs.json) · [Device trace](../qualification/results/constellation/device.json)

## M5 · Incoming speech and confirmation

Envy used HTTP MCP through a temporary loopback adapter on its own host. It held a sender-scoped grant and the deployment cookie outside the agent prompt. Each allowed call was checked against the exact tool, event ID and synthetic arguments. Envy published the notice and question and later called `minute_status` on its own key. The same ACP session hash appears on the publish and retrieval records. This exercises an authorized agent tool call. Always-on monitoring still requires the owner’s event policy.

The notice completed without microphone activation. Only a fully rendered question and prompt acknowledgment opened the automatic session. In the first build “Envy” was recognized as “ND” or “NV.” Neither received an answer. The revised command “Answer this question” selects only the current acknowledged question and keeps the named readback. An early confirmation interrupted one readback. The wearer can reopen the call while the question is current. The subsequent complete readback and separate “Confirm reply” yielded **Emerald Green**, which Envy retrieved. Wrath and Flask could not read the key. Retrying the identical question returned the recorded answer without a second delivery.

The hosted quiet-hours test used another disposable principal. The muted gateway returned HTTP 204 while leaving the notice queued. The same event on the enabled deployment produced 208,800 audio bytes and closed on its exact acknowledgment. [Gateway transactions](../qualification/results/constellation/transactions.json)

Two additional automatic calls exposed intermittent failures. One repeated the sender without completing the confirmation. Another lost the voice link after playback and the test withheld confirmation. Neither recorded an answer. A successful manual recovery does not guarantee every automatic attempt succeeds.

## M6 · Installation and recovery

A clean ARM64 Linux container with networking disabled installed the checksum-verified Instance and Observatory releases, registered the agent, checked the pinned identity and ACP handshake, refused to overwrite it, then independently verified the registration. The clean install used a synthetic grant without a provider call. The metered profile evidence came from the separate live installation.

Each badge trial used a fresh full-chip digest check against the private 16 MiB snapshot, both original reads and the preceding verified receipt. Only the application sectors were replaced. The [temporary test driver](../qualification/constellation/prepare.py) uses the branch inbox, question controller and live DSP with a pinned staging host, no touch input and a RAM-only test credential. Outside individually armed windows it sends silence. Each window is bounded by both 190 frames and 3.8 seconds. The host played synthetic speech through its speaker to the badge microphone. The temporary firmware is unsuitable for normal use.

[Restoration receipts](../qualification/results/constellation/restoration.json) include the initial and restored application sector digests. The protected prefix and all following sectors matched the preflight snapshot. Restored 0.7.13 rejoined existing Wi-Fi at volume 100 and completed 100 silent authenticated exchanges. [Earlier interrupted playback and offline recovery](../qualification/results/constellation-speaker.json) used a separate speaker-only fixture.

## Recheck

Run from the root with the [build prerequisites](installation.md#reproduce-the-build). The first command checks the published files against one another, including PCM hashes, session ownership, receipt ordering and restoration digests. It does not rerun hardware or hosted agents.

```sh
python3 -B qualification/constellation/verify.py
sh qualification/constellation/reproduce.sh
sh qualification/verify-local.sh
sh scripts/build.sh
```

The local suite passed Lean, C++ firmware harnesses, the Python agent and worker tests, Go, five live audio tests and 125 backend tests. The ordinary ESP-IDF 5.5.4 build also passed. Private credentials, raw microphone samples and flash images are excluded.
