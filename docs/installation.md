# Use and configure Miss Minute

## Start and use

On a paired badge, swipe to **Phone setup** if Wi-Fi needs configuring. Scan the Wi-Fi QR, tap once, scan the setup QR and select a 2.4 GHz network. Keep the existing assistant pairing. The badge remembers up to six networks. Use **Debug → Test Vercel** for a silent connectivity check.

Choose **Wi-Fi Live** in Settings. Hold the clock face until the cream bars appear, release and speak. Talk over the reply to interrupt it. Tap during speech to cut playback or while listening to close the microphone. [Try the interruption check](../qualification/Acceptance.md).

The paired badge works away from home with internet access. Ordinary voice requires the gateway and its configured services. A named handoff also needs the private worker. A trusted host must stay online if you select SSH forwarding.

## Configure services

1. **Gateway.** Build [backend](../backend/) with Node 26 and the Go version in its module file. Retain the paired verifier and private Blob binding. Keep provider credentials and metering on the service. Check [usage](costs.md) before live calls.
2. **Profile.** Deploy [Eve](../eve/README.md) separately with its own private Blob store. The gateway and Eve share a dedicated signing key. Keep badge and worker credentials separate.
3. **Observatory.** [Install the Instance](../constellation/README.md#install-the-observatory-test-agent) and verify its identity. Choose a disposable workspace for isolated tests. Pair a profile only when both clients should recall the same preferences.
4. **Agent features.** Enable [incoming speech](../constellation/README.md#enable-agent-initiated-speech) and [outbound agents](../constellation/README.md#enable-outbound-private-agents) independently. Verify each sender, recipient and session binding before use.

## Reproduce the build

Begin at the source root. The verified Mac environment uses Node 26.5, npm, Go 1.27.5, Lean 4.36, Git, Python 3, C++17 and Docker with ESP-IDF 5.5.4. Install the Python dependencies from scripts/requirements.txt. Use a disposable checkout for clean dependency installation. The software checks make no provider calls.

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

The build script resolves two local driver paths from the lock template. The normal image includes response scoping.

Build output is local. For the evidence checks, see [qualification](../QUALIFICATION.md).
