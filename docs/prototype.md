# Miss Minute Agent 0.4.1

[Live conversations](live.md) use the public Vercel gateway over Wi-Fi. USB is optional after pairing.

## Use the badge

Swipe about a finger width immediately from the idle display to open Settings. Tap the left or right side of the **Volume** row to adjust the codec in steps of five from 5 to 100. The default is 80. The setting is stored separately from Wi-Fi and the token. Use **Test speaker** to hear two short tones without Wi-Fi or a microphone. Use **Phone setup** to start a temporary hotspot. Tap **Back** to return to the meter.

1. Swipe, tap **Phone setup** and wait for the scan. Use the phone camera on the first QR to join **Miss-Minute**. Stay connected through the offline warning. The random password is also on the display.
2. Tap the badge once. Scan the second QR or open [the setup page](http://192.168.4.1/) on the phone. The temporary WPA2 network allows one client. The page uses local HTTP and the hotspot closes after saving, a second tap or five minutes.
3. Pick a nearby 2.4 GHz WPA2 network or enter its name manually. Use a phone hotspot if the venue requires a browser login. A phone hosting the hotspot may need a second phone for setup. Leave the password blank only for a saved network. **Assistant** contains the HTTPS Vercel origin and workspace token. Leave these alone when changing Wi-Fi. Changing origin requires a replacement badge token. Never enter an OpenAI or Vercel account key.
4. Choose **Connect badge**. Check **Wi-Fi connected** and the network name. **Syncing clock** means TLS time is still pending. The badge saves a profile after getting an IP address, remembers three networks, and rolls back a failed new connection after 18 seconds. The original board has unencrypted flash. Keep it and any backups private.
5. Hold until **Live**, release and speak. Tap during playback to interrupt or tap while listening to close. To switch to batch mode tap the top settings row, then **Back**.

On a paired Mac, the optional command `.private/tools/bin/python scripts/mac_wifi.py 'NETWORK NAME'` checks the USB binding, scans for that exact network and authenticates a fresh challenge before asking Keychain for only that Wi-Fi password. Approve once on the Mac. It transfers the password to the badge over USB using AES-GCM with the network name as authenticated data. The Mac stays on its current Wi-Fi. A silent gateway check follows the join.

To provision without Keychain, put a single `WIFI_PASSWORD="your password"` line in the project root's owner-only, Git-ignored `.env` file. Run `.private/tools/bin/python scripts/mac_wifi.py --from-env 'NETWORK NAME'`. The tool reads the literal value between the quotes after verifying the badge. It does not evaluate shell expressions, export the file, or send the password to Vercel. Once the badge reconnects independently you can remove just the Wi-Fi line.

## Batch mode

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

Deploy only `backend/` to Vercel with Node 24, the Go runtime in `go.mod`, a private Blob store and a sensitive production OPENAI_API_KEY. See [Wrath](constellation.md) for private Tailscale configuration. Live Wi-Fi uses `wss://miss-minute-agent.vercel.app/api/voice` with the signed badge token in the Authorization header. The stable route is `https://miss-minute-agent.vercel.app/api/turn`. Pass the assistant token as a Bearer credential. GET returns only the profile and active turn count, POST accepts 0.25–12 seconds of PCM as application/octet-stream and returns up to 24 seconds of PCM, and DELETE resets only that workspace.

Each signed token binds a single workspace. The server verifies it before deriving a storage path. Batch mode creates a new OpenAI Realtime session per turn, replays up to eight recent text pairs and saves completed text exchanges with conditional writes. The app ignores history after 24 hours of inactivity and overwrites it on the next successful turn. This is not a timed deletion guarantee. No raw microphone audio is saved by the app. Vercel and OpenAI process audio and have their own retention policies.

## Build and verification

Run `./scripts/build.sh` with Docker. It uses ESP-IDF 5.5.4 and resolves two local driver paths from the lock template. Set MINUTE_IDF_IMAGE to select a compatible local Docker image. The generated default partition table differs from the original badge layout. Use only the application binary and the targeted process below.

```sh
(cd backend && node_modules/.bin/tsc --noEmit && npm test && go test ./api)
(cd live && npm test)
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
