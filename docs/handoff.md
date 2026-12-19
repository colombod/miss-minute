# Miss Minute engineering handoff

Use the clean local branch `codex/miss-minute-delivery`, based on `5d46457` from `codex/miss-minute-dec18`. The [delivery report](delivery.md) records the current test matrix and deployment decision. Use the [installation guide](installation.md) for reproduction. This worktree is separate from the original development directory and the prior private checkpoint.

## Earlier evidence

The following three observations predate the current delivery. Preserve the differences between them.

* Scripted voice on a physical badge answered two questions and resumed through 50 with the earlier staged relay.
* The listener interrupted the supervised conversation successfully and heard no answer. The host stopped after 29.485 s on a second mute edge and discarded the detailed trace. The missing reply remains unresolved. The relay's first audio event can represent silence. The downstream idle close cannot explain the earlier stop.
* The corrected host tolerates extra edges, records partial playback separately, and fails incomplete sessions. Synthetic tests exercise the real relay and firmware TX method with simulated codec calls. Neither a write receipt nor a simulated output proves intelligible sound.

The physical release criterion is audible interruption, answer and continuation without spontaneous cutoffs. The bounded microphone trial on 09ae26b captured both correct answers and the count through fifty with exactly two cuts. The [delivery report](delivery.md) separates this result from normal startup and service deployment. Measure local suppression separately from question end to answer. The 300 ms comparison is diagnostic. The arithmetic scenario does not test cloud persistence, phone setup or Wrath.

## Where the system runs

```mermaid
flowchart LR
  Badge[ESP32-S3 badge] <-->|authenticated WSS /api/voice| Relay[Vercel voice function]
  Relay <-->|live audio and transcript events| Model[OpenAI GPT Live 1.1]
  Relay <-->|workspace history and outbox| Blob[Private Blob]
  Relay <-->|signed create and stream grants| Eve[Separate Eve service]
  Eve <-->|principal-scoped profile| Profile[Private profile storage]
  Relay -->|confirmed job| Tunnel[Vercel Go tunnel]
  Tunnel -->|private Tailscale| Worker[Home worker]
  Worker <--> Wrath[Constellation Wrath]
  Worker -->|authenticated result| Relay
```

[Architecture and retention](architecture.md) · [Device and power](power.md) · [Phone setup](prototype.md) · [Wrath and its worker](constellation.md) · [Eve](../eve/README.md)

The [voice endpoint](../backend/api/voice.ts) verifies a [signed workspace](../backend/lib/access.ts) before upgrading. Keep provider and tunnel credentials on the server. The badge retains Wi-Fi profiles and pairing in flash. Live model state belongs to the provider connection. [Turn completion](../backend/lib/live-turn.mjs), [count checkpoints](../backend/lib/count-progress.mjs), the [outbox](../backend/lib/outbox.ts) and the [Wrath job](../backend/lib/wrath.ts) have different lifetimes. Speaker activity alone does not commit a conversation. A fresh provider session cannot restore unsaved model state.

## Follow one interruption

1. [Duplex tasks](../firmware/main/duplex.inc) sample at 24 kHz. Slots 1 and 3 supply microphones, slot 0 the electrical reference. RX and TX run independently on core 0. The coordinator processes frames on core 1. The [scope worker](../firmware/main/scoped_worker.inc) pairs two 10 ms halves and excludes mixed response IDs. ESP-SR processes outgoing speech. The local interruption decision uses the synchronized channels.
2. [Residual front end](../firmware/main/residual/front.cpp) applies a 384-tap FIR with an eight-sample microphone delay. The [frozen GRU](../firmware/main/paired-intent/detector.hpp) consumes 96 features with 48 hidden units. A score of at least 0.85 advances a run. [Response scoping](../firmware/main/turn-guard/scope.hpp) resets state at a new reply unless ongoing speech has to finish. The [stream](../firmware/main/turn-guard/stream.cpp) uses the run length, not the standalone onset latch.
3. [Temporal evidence](../firmware/main/turn-guard/temporal.hpp) compares three active frames against prediction similarity and a history of residual energy. [Acoustic history](../firmware/main/acoustic_history.hpp) tests novelty against the previous 15 ratios and screens tracking, impulses and shared periodicity. [Paced playback](../firmware/main/pace_commit.hpp) checks whether the residual follows the prediction. A veto leaves the reply eligible. This is echo rejection, not speaker identification.
4. Only the matching blocked reply is muted. [ReplyScope](../firmware/main/reply_scope.hpp) carries ownership through 35 quiet ticks without fabricating a played frame. [Gateway](../firmware/main/gateway.hpp) batches three 20 ms blocks of 480 mono samples, each coded in 244 bytes. The [wire decoder](../backend/lib/wire.mjs) separates evidence 1 votes from real write receipts. A receipt requires both half-writes, an unchanged epoch and no mute. The sparse return preserves control flags even in silence.
5. The [relay](../backend/lib/live.mjs) detaches unacknowledged playback and retains microphone pre-roll. [Provisional handling](../backend/lib/provisional.mjs) replays the suffix after 40 quiet ticks or replaces the provider on confirmation. The 800 ms window is a decision bound. It is not the measured silence a user hears. Generation checks discard stale audio. A confirmed replacement must recognize input before output becomes eligible.
6. For a missing answer, compare recognition, nonquiet offer sequence, receipt, selected response, mute edges and electrical reference. The host field named receipt is a response owner, not a speaker write. [Playback summary](../qualification/replay/pilot_call.py) survives partial capture. [Word scoring](../qualification/replay/pilot_words.py) is separate. Without actual spoken output, leave the result failed or unknown.

## Reproduce locally without a provider

Run from the root with Node 26, npm, Lean 4.36, C++17 and Go matching backend/go.mod. Use the configured npm feed. The generated Eve client comes from the npm package. The separate Eve service has its own lockfile.

```sh
export ONNXRUNTIME_NODE_INSTALL=skip
npm ci --prefix backend --no-audit --no-fund
npm ci --prefix eve --no-audit --no-fund
npm run build --prefix eve
npm ci --prefix live --ignore-scripts --no-audit --no-fund
npm test --prefix live
sh qualification/check.sh
(cd backend && go test ./api)
```

For the same sequence in a disposable checkout, run `sh qualification/verify-local.sh`. npm ci replaces the three node_modules directories.

The check compiles Lean contracts, checks exported vectors, runs C++ host tests, [scripted replacement and silence controls](../scripts/check_handoff.mjs), checks the meter patch and TypeScript, and runs Node tests. The proofs cover modeled properties only. Historical remote scripts, provider probes and device installers are outside this command. Do not run them as unit tests.

Build the firmware with `sh scripts/build.sh` using Docker ESP-IDF 5.5.4. The build enables MINUTE_RESPONSE_SCOPE. Use the resulting app image only with the identity-bound backup and restore workflow. Never use a whole-chip flash command on a paired badge. [Firmware notes](firmware.md) and [historical lab notes](../QUALIFICATION.md) describe different revisions.

## Recovery and privacy

The supervised run used 674c661. Host correction ee3ae2b, relay evidence 1c1a0cd and playback test 14dc0a0 followed. Commit 4fba7b8 restored the separate Eve project and additional tests and proofs. A protected unaliased stage dpl_DjcSSC82kJ8aEsfzVryY82vLbHGF was built with the one-shot overlay. Both production aliases still resolved to dpl_CW73DqAjcx3Xfzu58rF4Ry9ZL9rE at verification. No badge install, temporary access grant or paid session was started on that new stage.

[Qualification](../qualification/) contains the meter patch and pilot tooling. Historical scripts can pin a spent deployment or depend on the originating Mac. Never recycle a started package. Source control deliberately excludes credentials, NVS images, backups, raw captures and private fixture directories. Historical experiment reports may reference private evidence unavailable in a clean clone. A source build cannot prove the identity of installed firmware.
