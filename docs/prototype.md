# Miss Minute Agent 0.2.0

[Live USB conversations](live.md) start with a single press. The steps below cover the standalone Wi-Fi and USB batch modes.

## Use the badge

Swipe about a finger width immediately from the idle display to open Settings. Tap the left or right side of the **Volume** row to adjust the codec in steps of five from 5 to 100. The default is 80. The setting is stored separately from Wi-Fi and the token. Use **Test speaker** to hear two short tones without Wi-Fi or a microphone. Use **Phone setup** to start a temporary hotspot. Tap **Back** to return to the meter.

1. Join **Miss-Minute** on a phone using the random password shown on the badge. Stay connected through the phone’s offline warning.
2. Open `http://192.168.4.1` on the phone. The setup page runs over HTTP inside the temporary WPA2 network. Keep the display password private. The network allows one client and closes on save, tap-to-close or after three minutes.
3. Enter the 2.4 GHz WPA2 network name and password. For this deployment keep `https://miss-minute-agent.vercel.app`. A pre-paired badge shows **Already paired**. Leave the token blank to keep that pairing. A different Vercel origin requires a replacement assistant token. Never enter an OpenAI key or a Vercel account access token here.
4. Save and wait for Wi-Fi and clock synchronization. The badge retains the profile in a dedicated NVS namespace. The original hardware has flash encryption disabled. Physical access to a backup or the board may expose the profile. A saved profile is separate from network or voice success.

Hold the center still until **Listening**, speak, then release. Recording stops at 12 seconds. The badge shows a meter while recording and while playing the AI-generated voice. Tap while speaking to mute the remaining playback. This stops local audio after the next block. The server may already have saved the full response. There is no always-on listening or remote task cancellation.

Try “Remember the codeword blueberry.” After the reply ask “What was my codeword?” Check audible clarity and response timing. Repeat after a reboot to check persistence. The badge sends mono PCM16 at 24 kHz to the backend over HTTPS when Wi-Fi is configured. Until then the USB relay can send completed turns through the Mac. The board does not silently send a failed network turn twice.

## Send a message

See [Wrath voice handoff](constellation.md) for the readback, confirmation and status commands. Tap to stop local playback. Cancelling a queued message requires a separate voice turn.

## Pairing and local tools

Use Python 3, Node 24 and a verified serial binding. Keep all private files under `.private/` outside source control. Example binding in `.private/device.json` with dummy values:

```json
{"mac":"00:11:22:33:44:55","port":"/dev/cu.usbmodemEXAMPLE"}
```

```sh
umask 077
mkdir -p .private
python3 -m venv .private/tools
.private/tools/bin/python -m pip install -r scripts/requirements.txt
(cd backend && npm ci)
```

The pairing Mac holds an Ed25519 issuer key at `.private/relay.pem`. Only its public key is deployed. On a fresh independent deployment, `scripts/pair.py badge --initialize` creates a new signing key, public verifier and workspace token. Run through the project Python environment. Changing the verifier requires redeployment and invalidates earlier pairings. For the existing issuer use `.private/tools/bin/python scripts/pair.py NAME` with a fresh name to mint a separate workspace. Do not initialize a new issuer on a machine that should retain access to existing workspaces.

Use `.private/tools/bin/python scripts/relay.py --pair --check` to install the initial badge credential from `.private/badge.token` by USB. Pairing is refused when a token already exists. The phone form can replace it. A bearer token grants access to the corresponding workspace. Keep it private. Tokens in this prototype have no expiry or individual revocation service yet.

Start the per-turn USB relay with `./scripts/start.sh --batch`. Stop it before running another serial command. For a local-only backend use `./scripts/start.sh --local` with OPENAI_API_KEY set in the shell. Use `scripts/relay.py --check` for a handshake, or supply `--speaker-test PATH --check` for an existing 24 kHz mono signed little-endian 16-bit PCM file. This last test uses USB and the speaker without recording. I²S completion alone cannot prove audibility.

## Backend

Deploy only `backend/` to Vercel with Node 24, a private Blob store and a sensitive production OPENAI_API_KEY. The stable route is `https://miss-minute-agent.vercel.app/api/turn`. Pass the assistant token as a Bearer credential. GET returns only the profile and active turn count, POST accepts 0.25–12 seconds of PCM as application/octet-stream and returns up to 24 seconds of PCM, and DELETE resets only that workspace.

Each signed token binds a single workspace. The server verifies it before deriving a storage path. It creates a new OpenAI Realtime session per turn, replays up to eight recent text pairs and saves completed text exchanges with conditional writes. The app ignores history after 24 hours of inactivity and overwrites it on the next successful turn. This is not a timed deletion guarantee. No raw microphone audio is saved by the app. Vercel and OpenAI process audio and have their own retention policies.

## Build and verification

Run `./scripts/build.sh` with Docker. It uses ESP-IDF 5.5.4 and resolves two local driver paths from the lock template. Set MINUTE_IDF_IMAGE to select a compatible local Docker image. The generated default partition table differs from the original badge layout. Use only the application binary and the targeted process below.

```sh
(cd backend && node_modules/.bin/tsc --noEmit && npm test)
.private/tools/bin/python scripts/test_prototype.py
.private/tools/bin/python scripts/test_install.py
.private/tools/bin/python scripts/test_wrath.py
./preview/build.sh
```

The meter preview omits the text overlay rendered by LVGL. The live cloud test needs disposable credentials named test-a and test-b plus two synthetic PCM files in the private folder. It deliberately resets those test sessions and uses billable API calls.

## Backup and recovery

The original 16 MiB image is private. Treat both copies like credentials. The backup script verifies USB identity, ROM MAC, security and capacity, compares two reads, checks file content and matches the chip digest. Its receipt is `verified.json`. A copy on the same disk protects against a failed flash only. A complete device restore has not been demonstrated.

The installed partition table on this unit starts the factory app at **0x20000**. Both OTA selection sectors were blank. A second app lives at 0x6C0000 and assets at 0xAC0000. Do not use the example’s default full-flash command or erase the chip. Stop the relay before using flash tools.

The installer requires a verified original backup directory, the exact candidate binary and its trusted SHA-256. With no flags it validates files offline. `--apply` writes only the candidate’s sectors, preserves the last partial sector, reads back every written byte and compares both surrounding ranges before reboot. An intent file without a verified receipt means stop and inspect before attempting anything else.

To plan a reversal using the original backup and **the same installed candidate**, pass `--restore` to `scripts/install.py` with those three arguments. Review the printed range before any authorized restore with `--restore --apply`. The tool rejects an unexpected current app or partition map. Keep the candidate binary beside the private backup for this reason.
