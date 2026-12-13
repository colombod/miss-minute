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

## First handoff

Start with a read-only question for **Flask**, the agent responsible for the team's records. Ask “What have we actually verified about the badge speaker?” The voice assistant should offer to ask Flask in the paired project. Send only the confirmed question, job ID and approved project reference. Flask may have no record of the test. In that case the correct answer is “I couldn't find a speaker test in the project records.” A successful driver write alone cannot establish that the speaker was audible.

The following candidates were identified from the configured purposes on the home server. The worker must check the actual permissions and capabilities of the installed instance before enabling each route.

| Spoken request | Proposed destination | What the badge should get back |
| --- | --- | --- |
| “What did we decide last time?” | Flask | A short answer and a source reference, or a gap in the record |
| “Check the phone setup flow.” | Envy | Observed passes, failures and any physical checks still needed |
| “Find out why the speaker is silent.” | Winry | Diagnosis and a proposed test, with a separate decision before device changes |
| “Coordinate the fix and have it reviewed.” | Wrath | A plan, explicit approval requests and a final report with evidence |

Keep the voice assistant available while a job runs. A tap silences playback. “Hold on, only check USB” should request a pause, wait for an acknowledgment, and offer the revised scope in the same session. “Hand it to Envy” should name the new recipient and summarize the material that would be shared. After confirmation, record a linked handoff with a separate native session for the recipient. If pause or cancellation is unsupported, report that the original work may still be running and avoid starting a second writer.

## Durable binding

For each confirmed handoff, persist a random job ID and the initiating workspace. The home side binds it to a named instance ID, remote work directory and exact ACP session ID. Keep the device bearer credential separate from the worker credential. The role that submits a job must never be able to claim jobs for other users. Use a queue or database supporting atomic claims and leases before enabling parallel work. The current conversation Blob is only for short sequential turns.

Use an idempotency key before dispatch and reconcile an interrupted response before any retry. A worker restart after dispatch must resume or report an unknown outcome. Never send a duplicate prompt to the latest active conversation. Store finished text and speak only a short summary. Forward tool approval requests as explicit pending decisions. Test sleep and reconnect, a second device, worker loss, token rotation, approval denial and the cancellation race against completion before live delegation.
