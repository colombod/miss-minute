# Miss Minute voice and memory experiment

The adapter streams synthetic speech to GPT-Live 1.1 at 24 kHz. A request for Wrath's status triggers a client delegation. The adapter sends the transcript to a local eve 1.9.0 agent using GPT-6 Luna. Luna calls `waiting_on`, and the adapter returns the sentence to the original voice session unless the user has interrupted the lookup.

The installed badge continues to use the [existing gateway](../../backend/api/voice.ts). This experiment has a localhost-only eve channel, its own Node 26 dependencies and no dispatch tool. The test mailbox is the only Vercel data source used here. Production conversations, credentials and worker messages are outside the experiment.

## Observations on 14 December 2026

| Test | Result |
| --- | --- |
| Interrupt counting | The correction “Stop. Just say pineapple” redirected the live response before the count finished. |
| Read an assigned task | The simulated register returned a claimed Cobalt train timetable comparison. A successful run took 2.82 seconds from delegation to Luna's answer. The voice acknowledged the request and read back the task and its status. |
| Interrupt an outstanding lookup | The adapter sent the correction about 300 ms after delegation. The server returned the synthetic task while the conversation was live. The adapter withheld the result and the voice switched to pineapple. |
| Reconnect and recall | A fresh eve client attached to the same session and got its random ticket code. A second session remembered the explicitly saved theme and omitted that ticket. |
| Read the deployed Vercel mailbox | An unauthenticated GET returned 401. The isolated test workspace returned 200 and phase `none`. The spoken lookup reported no pending work. |
| Check the physical badge separately | The installed firmware on USB 11101 reported pairing and Wi-Fi ready. The badge completed 100 silent frame exchanges with the current Vercel endpoint. |

The clips are synthetic. Replays combine the PCM sent and received, aligned at the start of each track. They do not measure acoustic echo, playback buffering or microphone performance. The tests check model transcripts, non-silent audio, the Live closing event, tool events and session replies. The WebSocket transport reported 1006 after the application-level `session.closed` event with usage. Clean transport shutdown still needs investigation.

A run shortened the task to “it.” The voice instructions now ask for the full backend sentence. The test still rejects a missing task title. Tool calls can repeat, so the memory test checks that new reads returned results on the relevant turn. A write tool would need deduplication and explicit confirmation.

One WebSocket attempt failed before the session started. The runner permits a single retry before session startup. Once speech begins, a failed turn stops the run to avoid replaying a request.

The interruption guard handles a few explicit English phrases during a single outstanding read. It cannot retract audio already sent, distinguish every use of “stop,” or cancel someone else's work. General steering needs turn IDs and explicit supersession. This test exercises one local principal in a running process. It leaves server restarts, isolation across authenticated principals and off-site badge audio for a private deployment test.

## Run locally

Use Node 26, macOS `say` with the Samantha voice and FFmpeg. Run from this directory. The offline checks and build require no model calls.

```sh
npm ci
npm test
npm run build
npm run fixtures
```

For the paid tests, supply `OPENAI_API_KEY` through the environment of both terminals. Start the server in one terminal. Use a fresh process for a clean memory test. Restart it after editing agent files if file watching is unavailable.

```sh
npm run dev
```

In a second terminal run the suite. Individual voice modes are `interrupt`, `status` and `steer`.

```sh
npm run test:live
npm run replay
```

The audio and transcript traces are written to the ignored project directory `.private/eve-audio/`. Replays overwrite files of the same name. The profile probe writes randomly named test preferences. Keep the local development principal separate from real profiles.

### Read-only Vercel check

Stop the fixture server. Supply a dedicated, empty Miss Minute test workspace bearer token as `MINUTE_TEST_TOKEN` to the server only. Keep the actual badge token and Vercel account credentials out of the lab.

```sh
MINUTE_LAB_REGISTER=vercel npm run dev
```

Run `npm run test:bridge` and then `npm run replay` from the second terminal. The test expects an empty register. The [adapter](mailbox.ts) only performs a GET against the fixed Miss Minute URL and forwards the validated agent and phase. A missing credential or failed read raises an error. It never substitutes the simulated task on a Vercel read failure.

See [Live WebSockets](https://developers.openai.com/api/docs/guides/voice-websockets), [client delegation](https://developers.openai.com/api/docs/guides/live-delegation) and the [architecture proposal](https://github.com/colombod/miss-minute/blob/ab9193da23dbb94b930c55b67dbe29ba6d77032a/docs/agent-options.md).
