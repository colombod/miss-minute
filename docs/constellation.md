# Home agent handoff

This is a proposed integration. The live prototype uses OpenAI Realtime and Vercel for voice and storage. No Constellation jobs are dispatched yet.

**Example.** Say “Have my project agent check the latest build.” Miss Minute should name the proposed agent and workspace and ask for confirmation. Once a home worker acknowledges the job, the badge can say “It’s running at home.” Tap to stop that sentence without stopping the build check. Ask “How far did it get?” after reconnecting to resume the same job. Only “Cancel the build check” should request cancellation of the remote task. The UI should distinguish requested, confirmed, completed and unknown outcomes.

## Boundaries

| Component | Responsibility |
| --- | --- |
| Badge | Capture, playback, interrupt and visible state. Present permission questions to the user. |
| Vercel | Authenticate the assistant workspace. Keep a small durable mailbox, session bindings and checkpoints. Never run shell commands or accept an arbitrary destination from the device. |
| Home worker | Make outbound authenticated HTTPS requests to claim and update jobs. Resolve the approved local agent, workspace and permissions. Keep agent credentials and tool execution at home. |
| Constellation | Perform longer work in a durable native session using the [Microsoft Constellation runtime](https://github.com/microsoft/amplifier-constellation-runtime) or an existing [installed instance](https://github.com/microsoft/amplifier-constellation-instance). |

The designated host is `amplifier-srv-01`. A worker running there can use local connections. A worker elsewhere on the tailnet can connect to that host over Tailscale. Neither Vercel nor the badge needs a tailnet key or direct inbound access. The server had 11 running instance services during discovery. No specific instance, workspace, session or permission set was selected.

## Durable binding

For each confirmed handoff, persist a random job ID and the initiating workspace. The home side binds it to a named instance ID, remote work directory and exact ACP session ID. Keep the device bearer credential separate from the worker credential. The role that submits a job must never be able to claim jobs for other users. Use a queue or database supporting atomic claims and leases before enabling parallel work. The current conversation Blob is only for short sequential turns.

Use an idempotency key before dispatch and reconcile an interrupted response before any retry. A worker restart after dispatch must resume or report an unknown outcome. Never send a duplicate prompt to the latest active conversation. Store finished text and speak only a short summary. Forward tool approval requests as explicit pending decisions. Test sleep and reconnect, a second device, worker loss, token rotation, approval denial and the cancellation race against completion before live delegation.
