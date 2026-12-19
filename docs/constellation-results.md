# Constellation review evidence

[Operator guide and architecture](../constellation/README.md) · [Installed 0.7.13 release](delivery.md)

**Test installation only.** The new Instance is registered as **Miss Minute (test)** in the private Observatory. The 0.8.0-rc1 source is for review. The wearable production deployment, worker and other agents have not been upgraded.

| Milestone | Observed | Remaining live acceptance |
| --- | --- | --- |
| M1 · Identity | Observatory 0.12.6 inspected the pinned loopback Instance 0.22.23 as reachable. Its ACP probe reported the Miss Minute Eve backend and session loading. An Observatory prompt reached the Vercel gateway and returned the generated theme. | Check the wearable owner's intended management permissions before wider installation. |
| M2 · Continuity | Restarted the test Instance. A fresh conversation recalled the exact random preference. A new ACP connection loaded the first session and replayed the user and agent chunks. Two profile entries settled for $0.003139 in the gateway ledger. | The test used its own principal. Shared-profile scope and separation from voice receipts passed offline. The owner's profile was not paired to Observatory. |
| M3 · Collaboration | Tailscale host identity matched the bridge pin. Wrath, Envy, Flask and Winry Rockbell were enabled with matching installed identities. Tests covered readback, inactive recipients, one-time claim and status. | No messages sent to additional live agents. No worker or tailnet policy changes. |
| M4 · Mobility | On the current away-from-home network the physical badge rejoined after a reboot. Isolated synthetic playback survived an interruption, a second arrival while offline and another boot. | No forced home-server outage or change of access point. Loss and uncertain delivery are tested separately in software. |
| M5 · Incoming voice | The HTTP MCP tool and inbox handlers passed synthetic playback, duplicate, quiet-hour, reply, cross-sender and receipt tests. Host tests exercised the firmware's opt-in microphone trigger. Physical results cover the speaker path below. | A real originating agent, deployed event service, spoken question, automatic mic window and returned human answer still need a combined trial. |
| M6 · Installation | Linux test instance registered and checked through the supplied verifier. Gateway and ESP32 review builds validated locally. | The test installation used the underlying CLI steps. The new installer has not been run on a second clean server. |

## Physical check

The paired USB identity, installed image, original double-read backup and full-chip snapshot matched before the app-only trial. The temporary firmware contained the [branch inbox controller](../firmware/main/inbox.inc) and a [speaker-only driver](../qualification/staged/inbox_fixture.py). It used short prerecorded clips from the separate Gate D service with an in-memory test credential. The first interruption was injected deliberately.

The [hardware result](../qualification/results/constellation-speaker.json) records 9,010 samples interrupted and retried, then 18,471 samples completed. The server rejected an out-of-order acknowledgement, recorded two closures and returned an empty inbox. The observations measure completed codec writes. They do not measure intelligibility, user consent, or physical microphone behavior.

Restoration returned the exact 0.7.13 binary. App readback, the protected prefix and all following sectors matched the pre-test snapshot. The restored badge reported volume 100, rejoined its existing Wi-Fi and passed 100 authenticated silent exchanges within one stable boot. The Mac and badge network settings were unchanged.

The final software run passed the Lean checks, 123 gateway tests, five live audio tests, six Python ACP and worker checks, three existing worker tests, Go and the C++ firmware harnesses. The normal ESP-IDF 5.5.4 build also succeeded. The two test service credentials expire on January 18, 2027 UTC. The transient service needs the documented start command after a server reboot.

## Reproduce the software checks

Run the following from the source root with [the local prerequisites](installation.md#reproduce-the-build). They require no service secrets or model calls.

```sh
sh qualification/verify-local.sh
.private/tools/bin/python -B constellation/check_grants.py
sh scripts/build.sh
```

The Python ACP fixture checks cancellation, identity separation, workspace restrictions, restart, failure and absent replay. Node uses synthetic Ed25519 issuers and replaces external storage, audio generation and billing in transport tests. The C++ harness drives the actual inbox code with simulated network and codec calls. The physical exercise additionally requires a verified paired device, the isolated Gate D setup and a protected restoration receipt.
