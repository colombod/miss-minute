# Miss Minute profile agent

The [gateway](../backend/) uses Eve for profile memory. A paired [Constellation Instance](../constellation/README.md) can access the same profile through its scoped gateway grant. The badge and the Instance keep separate conversations.

The Vercel project `miss-minute-eve` is separate from `miss-minute-agent`. Deploy this directory as its own project with Node 26 and `npm run build`. Link a **private** Blob store. The agent uses eve file memory scoped by principal. Set `OPENAI_API_KEY` and a dedicated random `MINUTE_EVE_SIGNING_KEY` as production secrets. The gateway needs the same signing key. Neither the badge token, badge private key nor Tailscale key belongs in this project. The [gateway client](../backend/lib/eve.mjs) pins the production hostname and signs a new request for each operation.

The route accepts session creation and read-only event streams for a specific server-issued session. A signed create grant cannot read a stream. Stream grants include the session ID in the HMAC and expire after 75 seconds. A new request creates a fresh session with the same principal. An eve profile is separate from the gateway's recent transcript and from the recipient agent’s session. File memory is model-maintained. Only request durable storage of non-sensitive facts. Clearing chat history does not remove a profile or job.

## Reproduce the checks

Use Node 26, npm, Lean 4.36 and Go as pinned in the repository. Install with `npm ci` in both `eve` and `backend`. Run `npm run build` in this directory and `sh contracts/check.sh` from the repository root. Run `go test ./api` in the gateway directory. The gateway postinstall step bundles the eve client to include its transitive dependencies.

Run `node qualification/profile-restart.mjs` from the repository root after installing the locked Eve dependencies. This check launches eight fresh processes with no inherited service credentials. It runs the gateway signer, channel authentication callback, principal scope, file memory tools and Vercel backend adapter. A local file fixture replaces Blob I/O and a test hook exposes the registered authentication function. The check covers recall, replacement, removal and isolation between two synthetic callers. The test uses Eve 1.9.0 internals and must be rechecked on SDK upgrades. The ordinary development backend is in memory. Persisted recall on Vercel requires a private store and a stable project, environment and caller identity.

The remaining checks create test data and consume provider resources. Keep validation files under the ignored `.private/` directory, readable only by the owner. The scripts use `eve-signing.token` for direct synthetic-principal tests and a dedicated signed `test-a.token` for gateway probes. Never copy a real wearer's token into that test file.

1. From `backend/`, run `node test/eve-remote.mjs create` once. The test saves a random preference and checks another workspace and stream access. Run `node test/eve-remote.mjs` after a new deployment against the same private store.
2. On macOS with FFmpeg run `sh test/fixtures.sh` to prepare synthetic clips. The local adapter tests use `OPENAI_API_KEY`. Run `node test/live-remote.mjs local handoff` with the simulated mailbox.
3. For the public gateway run `node test/live-remote.mjs default interrupt` and `node test/check-speech.mjs default-interrupt`. Repeat with `tap`, `save` and `recall`. These only exercise the microphone wire format using synthetic clips. The speech checker uploads that synthetic output for transcription. Inspect the returned words as well as frame counts.
4. To check the actual badge, use Debug → Test Vercel, then speak and interrupt on Wi-Fi. Only the wearer can confirm how quickly it stops audible playback. Use an expressly authorized test message for a real Wrath request and verify the corresponding reply. Never automatically repeat a handoff after an uncertain result.

See [the contracts](../contracts/README.md) for proof boundaries and evidence.
