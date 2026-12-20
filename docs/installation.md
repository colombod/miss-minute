# Install, configure and operate Miss Minute

Target board · [Waveshare ESP32-S3-Touch-LCD-1.85B, SKU 34554](https://www.waveshare.com/esp32-s3-touch-lcd-1.85b.htm?sku=34554)

**0.7.13 is installed on the paired badge.** The two production services are live. For everyday use, go to [Start and use](#start-and-use). The archive contains the source and normal app image. Credentials, backups, diagnostic firmware and room recordings are excluded.

## Reproduce the build

Begin at the source root. The verified Mac environment uses Node 26.5, npm, Go 1.27.5, Lean 4.36, Git, Python 3, C++17 and Docker with ESP-IDF 5.5.4. The Python hardware utilities need the packages in scripts/requirements.txt. Use a disposable checkout for clean dependency installation. The software checks make no provider calls.

```sh
umask 077
python3 -m venv .private/tools
.private/tools/bin/python -m pip install -r scripts/requirements.txt
sh qualification/verify-local.sh
sh scripts/build.sh
shasum -a 256 firmware/build/miss-minute-agent.bin
PYTHONPATH=scripts:qualification/replay .private/tools/bin/python -B -m unittest \
  test_install test_prototype test_live test_wifi test_wrath test_stop_evidence \
  test_gate_c test_gate_c_loop test_score test_pilot
```

The build script resolves two local driver paths from the lock template. The normal image includes response scoping. Do not apply a qualification patch. Build timestamps or checkout paths can change the binary digest. Verify the packaged image against the supplied checksum manifest. The simulator tests require the built image. The [staged harness](../qualification/staged/README.md) additionally uses macOS speech synthesis, FFmpeg and Swift. The archived replay wrapper needs private historical fixtures.

## Configure services

1. Keep the existing pairing on this installation. A fresh independent issuer needs `.private/tools/bin/python scripts/pair.py badge --initialize` on its pairing Mac before deploying its public verifier. This invalidates previous pairings if used against an existing project. Never share the signing key or device token. The [pairing notes](prototype.md#pairing-and-local-tools) cover initial USB pairing and the phone alternative.
2. On Vercel, use the existing private Blob stores for their respective projects. Store OPENAI_API_KEY and the dedicated shared MINUTE_EVE_SIGNING_KEY as sensitive settings. Use a separate production TS_AUTHKEY only on the gateway for the [Wrath bridge](constellation.md). The [Eve service](../eve/README.md) builds from eve/ on Node 26. The gateway builds from backend/ on Node 26 (the package also accepts Node 24) with Go as pinned in go.mod. Each project needs its own private Blob binding. Keep account scoping, the service hostnames and existing signing material intact. The gateway and badge clients pin this installation's hosts. A new domain requires coordinated source and pairing changes.
3. For an authorized candidate deployment, link each source directory to its own project and verify the team and project first. In the linked gateway directory, `vercel deploy --prod --skip-domain --scope wintermute-team --yes --json` builds an unaliased stage. Confirm deployment protection, empty aliases, the old production destinations and the expected source revision. Verify 401 unpaired and 101 paired on the check-only socket. Authentication grants are temporary. Revoke them and verify production destinations after testing. Eve lookups target the configured production service even on a gateway stage. Do not promote until the physical gate and release authority are satisfied.
4. Wrath uses the private server's existing ACP session, signed worker credential, Tailscale policy and systemd service. Check `systemctl --user status miss-minute-wrath.service` on that server. A binding mismatch should stop dispatch. Preserve the prior binding before choosing a separate workspace. No home bridge is needed for ordinary counting or questions.

## Device and rollback

Use the Waveshare ESP32-S3-Touch-LCD-1.85B with 16 MiB flash. Match its USB serial, chip MAC and port before setting the private device binding in [setup](prototype.md). Stop any relay and close the serial monitor. Before the first Miss Minute installation, `.private/tools/bin/python scripts/backup.py` performs two full reads and checks the chip digest. For an existing installation use the original verified device backup, previous app and latest matching installation receipt. Retain a protected copy on separate storage. A snapshot of a running candidate cannot substitute for that original backup.

Example offline upgrade check for this installation, with paths supplied locally. Use a fresh private receipt directory populated with the two verified backup files, verified.json and the prior receipt.

```sh
.private/tools/bin/python scripts/install.py "$BACKUP" "$APP" "$SHA256" \
  --previous "$PREVIOUS_APP" --receipt "$PREVIOUS_RECEIPT"
```

The receipt argument is relative to the backup directory. Omit both upgrade options only for a verified first installation against the original backup. Review the sector range. After qualification and authorization, adding `--apply` writes only app sectors, checks readback and verifies surrounding regions. Never erase the chip or use the build's default full partition map. An intent without a matching verified receipt requires inspection before further writes.

To return to the previous app, reverse the two images, use the previous app's trusted hash and point to the newly installed image's verified receipt in a fresh copy of the same backup. Run the offline command first. Verify Wi-Fi, volume, pairing, check-only traffic and protected regions after recovery. Restore the prior verified Vercel deployment if a promoted release needs reversal. Keep the spending ledger and profile data intact.

## Start and use

On the paired badge, power up and wait for Wi-Fi. Swipe to **Phone setup** only if provisioning is needed. Scan the Wi-Fi QR, tap once, scan the setup QR, choose a 2.4 GHz network and keep the existing assistant pairing. **Debug → Test Vercel** runs a silent check. Use **Settings** to choose Live or one-turn mode.

Hold the face until the listening bars appear, release and speak. In Live mode speak over the answer to interrupt or tap to cut it. Tap while listening to close the microphone. Try the conversation below. Keep speaking normally while the device is counting. Wait for each answer before asking it to resume. Use “Remember that I prefer brief answers” for a non-sensitive preference. Ask what was saved in a fresh session. For Wrath, review the draft, explicitly confirm a send and ask for status. Unacknowledged responses remain queued for later playback. The badge polls while idle.

See [usage and spending](costs.md) before any billable test. If admission fails, check the ledger and service credentials. If the badge asks for repetition, restate the request. An accepted draft, a queued item or an interruption notice alone does not establish delivery.


## Replay the interruption check

1. Say “Count from one to fifty, one number per second.”
2. During a spoken number, say “Stop. What is two plus two?” Listen for four.
3. Say “Resume counting where you left off.” Expect the number after the last complete number you heard.
4. During another number, say “Stop. How many days in a week?” Listen for seven.
5. Say “Continue the count through fifty.” Check the last number and listen for any extra stop, missing word or repeat. Tap while listening to close the microphone.

This uses real microphone audio and incurs model charges. Normal Live operation sends microphone-derived frames during the active session. The qualification firmware's five-window limit applies only to the automated test.
