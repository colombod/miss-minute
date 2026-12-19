# Offline two-stop replay

From the repository root, use Python with NumPy, Node 26 and installed backend dependencies. The first command requires no private data. The second requires the existing private fixture directory. Both run locally without a listening socket, speaker, serial device, paid API or deployment.

```sh
python3 -B qualification/replay/test_score.py
python3 -B qualification/replay/prepare.py /path/to/private-fixtures
```

[prepare.py](prepare.py) checks the measurement and rollback SHA-256 values, two prompt hashes, relay sources and [clip and wire hashes](expect.json). Use the existing directory structure with mm-duy/run/meter, live-qualified/release, timed-wifi and gate-c-voice. No private inputs belong in Git. A changed pin requires explicit review.

The temporary build removes provider clients, remote tools and retry paths. Only the fixture event source can feed liveConversation. A signed check request cannot start playback. Replay requires the full lab, scoped fd1, adaptive sparse IMA3 profile. The local virtual client exercises admission and packet handling in memory. It simulates badge selection, votes and electrical attenuation. It cannot certify physical latency or the classifier.

Four slots begin at 3, 15, 27 and 39 s. Each has 450 frames of 24 kHz mono PCM at 20 ms per frame, a three-frame buffering offset and a silent tail. The first two are uninterrupted controls. The launcher checks complete control receipts on the adapter side and the measured prefix and control envelope on the host side. It aligns the probes to 800 ms into clip 65 and 6,800 ms into clip 414. Only IDs 2 and 5 may be requested, in order.

[launch.py](launch.py) consumes the paired 824-byte sample records and returns prompt IDs to a host. It opens no devices. [The transport](transport.py) binds the existing serial wrapper and validates the originating boot. Use the existing [acceptance checklist](../Acceptance.md).

The mic clock uses independent waveform correlation. Ambiguous peaks and offsets outside 80–120 ms fail. The [scorer](score.py) finds sustained low drive before consulting the mute record. It requires a matched active control, no premature fall, no rebound and the correct reply. The upper bound uses the right edge of a 10 ms quiet bin and subtracts the estimated onset less a 10 ms allowance. This allowance has synthetic validation only. A 300 ms bound fails.

The 51 s virtual run injects a 200 ms command delay and 20 ms output delay. Each synthetic upper bound is 240 ms. Negative runs cover missing or weak controls, ambiguous lead, extra mute, deadline, sequence, mic loss and a 60 ms command-to-output mismatch. The direct scoring tests include a coincident natural ending and exactly 300 ms.

## Sealed host wrapper

On the original Mac, from the workspace containing the private checkpoint worktree, run `.private/tools/bin/python -B .private/checkpoints/qualification/replay/host.py --dry`. This compiles the two-ID player without running it, verifies both backup reads and image transitions with device connection forbidden, and exercises the archived wrapper with fake I/O. It requires the private run archive, Swift compiler and local dependencies. `--package` performs the same checks and retains one fresh private directory at `.private/mm-duy/replay-once`. Neither mode uses serial, sound, credentials or a provider.

[Transport](transport.py) checks the boot again after the badge check handshake and requires the same ID at METEREND. A supervisor outside the reader sends the stop byte on completion, failure or wall deadline and cancels stalled reads. Up to three in-flight idle frames after sample 2550 are checked against the terminal counters. EOF, broken framing, a second launch attempt and any unexpected boot fail closed. Serial loss can prevent delivery of the stop byte. The replay server also expires at 60 seconds. Flash, verification and cleanup are outside the playback limit.

### Authorized protected run only

1. Set `D=.private/mm-duy/replay-once` from the workspace root. Verify the package seal and both production aliases. Copy only `$D/bench` to an isolated empty deployment directory. Use the existing Wintermute project with protected preview access, no provider credentials, no production target, no domains and no Git integration. Require the exact sealed source, no inherited provider config or clients and a separate deployment. Stop before access if isolation cannot be verified.
2. Use the linked CLI from the isolated copy with `vercel deploy --yes --target preview --scope wintermute-team --meta replaySeal="$(cat "$D/replay.sha")" --json` using an absolute D when changing directories. The CLI reserves --skip-domain for production. The preview must have an empty alias list. Save the private deployment JSON as `$D/url.txt`. Verify READY, preview, source, metadata and protection. Never upload the parent directory. Do not copy previous access files.
3. From the workspace root, run `.private/tools/bin/python -B "$D/session.py" --authorized-replay` once. The wrapper validates deployment and aliases, opens a deployment-only share for at most 20 minutes, checks 401/101, verifies the bound badge and snapshots rollback state. It uses the original app-only installer, temporary RAM volume 80 and built-in Mac speakers at 88%, then sends the boot-bound start after the stage check. Only the two approved prompts can play. No GPT, tool calls or retries.
4. On every outcome review the release receipt, unchanged protected ranges and settings, both restored volumes, revoked share and both unchanged aliases. Any missing receipt or failed readback leaves the gate open. Do not attempt a blind flash. Only accept two attributable bounds below 300 ms with uninterrupted controls and clean counters. No audio from the microphone is written to disk.

The private host dry run also requires pyserial, the three prior diagnostic logs and the staged report. [check_pty.py](check_pty.py) opens only an OS-created pseudo-terminal and replaces the prompt player. Its 20 ms cadence covers the first 700 records, then accelerates the remaining synthetic frames. It verifies the exact VAD banner against earlier archived lines. Reset, sequence loss and control mute are injected negatives. Rejections report phase, elapsed time, sample count and line size without logging the rejected bytes.

Run `.private/tools/bin/python -B .private/checkpoints/qualification/replay/check_timing.py` from the workspace for the separate staged evidence check. The clip-end calculation does not establish a speech endpoint. See the [decision criteria](../Acceptance.md).

## Supervised pilot

From the private workspace run `.private/tools/bin/python -B .private/checkpoints/qualification/replay/pilot.py --dry`. This uses the archived candidate, the local Whisper cache and a pseudo-terminal. The synthetic user track and archived output never go to a provider. The one-use package is already built. Preserve its seal, verify the bound badge and protected deployment, and never reuse a reservation.

Only after separate consent, the operator runs `.private/tools/bin/python -B -u .private/mm-duy/pilot-once/session.py --authorized-pilot` from the workspace. Notify the participant as soon as “Microphone open” appears. The participant only speaks. The host requests stop at 2,000 frames (40 seconds) and enforces a 45-second capture deadline. The existing remote relay retains its independent 150-second safety timer and three-session ceiling including replacements. No automatic retries. No Mac audio output or system volume changes. The meter sets badge volume 80 in RAM. The local analyzer retains only counters, timing estimates and recognized speaker words in private pilot.json. The live provider receives the badge microphone stream.

Check the protected link revocation, release readback, settings, original badge volume and aliases after exit. A successful process exit does not establish a correct conversation. Use the [listener criteria](../Acceptance.md).
