# Voice handoff to Wrath in 0.7.13

Release 0.7.13 routes handoffs to Wrath. For the review build, see [additional agents, incoming voice and Tailscale SSH](../constellation/README.md). The badge connects to the public Vercel deployment. A confirmed task goes through an ephemeral Tailscale connection from Vercel to `amplifier-srv-01`. The worker runs there alongside the existing Constellation instance. Normal voice turns have no dependency on that server.

| Say this in a separate turn | Result |
| --- | --- |
| “Who can I hand off to?” | Hear the recipient and available commands. |
| “Ask Wrath to reply with clock ready.” | Hear the draft and recipient. “Ask my agent…” also works. |
| “Confirm send.” | Queue the draft for the worker. A draft expires after two minutes. |
| “Cancel.” | Discard a draft or a queued message before pickup. |
| “Agent status.” | Hear the current state or Wrath’s reply. Repeat to check again. |

In a [live conversation](live.md), pause between instructions. In batch mode hold, speak and release for each step. If the readback is wrong, cancel and dictate again. Tapping during speech cuts the reply. In live mode it also requests model interruption and discards buffered audio. After pickup there is no remote cancellation. Completed replies enter the inbox. The badge polls while idle and acknowledges after playback. Ordinary questions stay with the voice model. Routing uses the current speech transcript and an explicit command parser. The model cannot select an instance, execute a command or confirm on the user’s behalf.

## Running the bridge

1. On the pairing Mac, run `.private/tools/bin/python scripts/wrath.py --issue` once for a new pairing. The worker credential is separate from the badge credential.
2. Run `.private/tools/bin/python scripts/install_home.py` over the existing SSH alias. This installs the systemd user service and private worker credential. A different saved ACP session stops the import. Use `systemctl --user status miss-minute-wrath.service` on the server to check it. Enable user lingering if it needs to survive logout.
3. Give `tag:miss-minute` access only to TCP 18443 on the intended server in your tailnet policy. Check existing broader grants. Create a reusable, ephemeral, tagged Tailscale auth key. Store it as sensitive production `TS_AUTHKEY` on Vercel and redeploy. Keep it off the badge. Replace it before expiry. Untagged nodes fail the identity check. The Go function also pins the SHA-256 of the server's stable Tailscale ID. Recheck that identity if the host is re-enrolled.
4. Test with a short message and verify the actual reply using **Agent status**. An accepted draft or queued message alone does not establish delivery.

The worker binds only to its Tailscale IPv4 address. It checks the peer tag with Tailscale WhoIs. The Go function verifies the dispatch signature and timestamp before joining the tailnet. It accepts no caller-supplied host. Only confirmed message text and a job identifier cross the private link. The worker presents that ID and the text digest to the Vercel mailbox over authenticated HTTPS. An atomic claim must succeed before Wrath sees the message. The reply returns through the authenticated HTTPS finish operation. There is no polling or LAN fallback.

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

### If the agent's provider changes

Loading a saved ACP session can succeed while the following prompt is rejected. Check the bound session's terminal event on the instance. For a provider binding rejection, verify both that the model never started and that input was never recorded. Inspect the active account and agent identity. Keep the existing binding for recovery. With no job active, archive the workspace-specific session pointer outside the worker's lookup name and create a fresh binding on the next explicit request. Do not copy previous conversations across provider identities or replay an uncertain job. The fresh session has no previous agent conversation.

The December 19 bridge check encountered this condition. The original binding was preserved. The replacement session returned the exact requested synthetic phrase through the Vercel mailbox in 11.1 seconds, measured from confirmation to observed completion including polling. This check covers the bridge and mailbox. It does not measure microphone recognition or speaker playback.
