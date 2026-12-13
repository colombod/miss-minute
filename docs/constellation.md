# Voice handoff to Wrath

Wrath is the only connected recipient for the paired badge. Its local worker runs on the Mac and opens an SSH connection over Tailscale to `amplifier-srv-01`. The existing Constellation instance runs there. Vercel has no SSH key or tailnet access.

| Say this in a separate press | Result |
| --- | --- |
| “Who can I hand off to?” | Hear the recipient and available commands. |
| “Ask Wrath to reply with clock ready.” | Hear the draft and recipient. “Ask my agent…” also works. |
| “Confirm send.” | Queue the draft for the worker. A draft expires after two minutes. |
| “Cancel.” | Discard a draft or a queued message before pickup. |
| “Agent status.” | Hear the current state or Wrath’s reply. Repeat to check again. |

In a [live conversation](live.md), pause between instructions. In batch mode hold, speak and release for each step. If the readback is wrong, cancel and dictate again. Tapping during speech cuts the reply. In live mode it also requests model interruption and discards buffered audio. There is no push notification or remote cancellation after pickup. Ordinary questions stay with OpenAI Realtime. Routing uses the current speech transcript and an explicit command parser. The model cannot select an instance, execute a command or confirm on the user’s behalf.

## Running the bridge

After pairing a new badge, issue a separate worker credential once on its pairing Mac. The issuer verifies the local badge token and signs a worker credential for that same workspace. Keep both in the ignored private directory. Do not copy the signing key to Vercel or the agent.

```sh
.private/tools/bin/python scripts/wrath.py --issue
.private/tools/bin/python scripts/wrath.py
```

For an existing pairing run only the second command. Use `--once` to check the mailbox once. The worker polls every ten seconds while running, which uses Vercel requests and private Blob reads even when idle. Stop it with Ctrl-C. It has no login or boot service. Run `scripts/start.sh` separately for USB voice. A Wi-Fi badge needs only the home worker for delivery. The optional local-only development server does not process handoffs.

## Delivery and permissions

The badge token authenticates voice turns and can query `GET /api/turn?handoff=status`. Only the worker role can claim or finish messages at `POST /api/wrath`. Each signed workspace has a private single-message mailbox, separate from the eight-turn conversation. Confirmed messages expire after ten minutes without pickup. A conditional write commits the claim before dispatch. A lost acknowledgment is never automatically retried. If a worker dies mid-dispatch, verify the existing session before resuming work. A completed reply is available for 24 hours. Expiration controls access and does not guarantee deletion. Resetting voice history does not delete the mailbox or the native Wrath conversation.

The worker starts the installed `agent-instance acp` client against Wrath’s own home. It verifies the instance title and saves the exact ACP session ID locally per badge workspace. Later turns use `session/load` and ignore replayed history. The worker accepts only text from the current session with terminal reason `end_turn`. It passes the confirmed text as JSON over stdin, never as a shell argument. It requests conversation only and denies interactive tool approvals. Existing server-side permissions still apply. The prompt is not a sandbox. Use this prototype for messages and advice.

The production smoke test used synthetic speech to request “clock ready”, confirmed in a second turn, checked the real response and verified the spoken status. A fresh ACP client also reopened that session successfully. A physical spoken handoff remains a separate check.

## Future multi-agent options

The [Microsoft Constellation runtime](https://github.com/microsoft/amplifier-constellation-runtime) supports the home installation. Other candidate agents were identified from their configured purposes. No automatic routing to them is enabled.

| Spoken request | Proposed destination | What the badge should get back |
| --- | --- | --- |
| “What did we decide last time?” | Flask | A short answer and a source reference, or a gap in the record |
| “Check the phone setup flow.” | Envy | Observed passes, failures and any physical checks still needed |
| “Find out why the speaker is silent.” | Winry | Diagnosis and a proposed test, with a separate decision before device changes |
| “Coordinate the fix and have it reviewed.” | Wrath | A plan, explicit approval requests and a final report with evidence |

Keep the voice assistant available while a job runs. A tap silences playback. “Hold on, only check USB” should request a pause, wait for an acknowledgment, and offer the revised scope in the same session. “Hand it to Envy” should name the new recipient and summarize the material that would be shared. After confirmation, record a linked handoff with a separate native session for the recipient. If pause or cancellation is unsupported, report that the original work may still be running and avoid starting a second writer.
