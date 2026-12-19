# Wi-Fi interruption integration

The candidate builds with `python3 scripts/build_scoped.py wifi`. The plain firmware build is unchanged by default. The opt-in build stages the exact response-scoped stream, optimized filter, GRU, weights and temporal guard from the private qualified artifacts and checks their digests. Use `python3 scripts/build_scoped.py usb` for the network-free replay build, then `sh scripts/check_wifi_scope.sh` for host checks. The host checks need the archived private recordings and ESP32 staging directory.

## Transport

The authenticated adaptive fd1 connection requests `X-Minute-Scope: 1`. Older badges never send it. The new relay applies it only to sparse, batched duplex Live connections outside diagnostic check mode. Audio flag 32 indicates scoped audio. Flag 64 marks the first emitted audio frame belonging to a new turn. Output chunks retain their generation while queued. A synthesized tag identifies a relay turn, since the upstream audio stream has no response ID. A new transcript turn or socket replacement invalidates old offers. Network gaps and sparse silence are not turn boundaries.

The coordinator assigns a monotonically increasing local ID when a marked block is selected. TX publishes the actual playing ID. RX pairs two consecutive 10 ms halves, using ID zero across a transition. The worker consumes original synchronized mic and reference data independently from the AFE uplink. An accepted ID blocks further audio and render credit on that ID. TX owns codec mute. A local block sends at most one spoken request, while touch still sends 255. Reconnection clears active playback without reusing the local serial. Unmarked replies retain legacy processing.

The existing IMA padding nibble carries 1 for a scoped request, outside normal fd1 evidence 8–15. Its control byte is the relative age (1–254) of the speaker offer. The relay removes the age from receipt accounting, verifies the offer is current, then hands off buffered AFE microphone frames through the existing replacement path. The current frame is included once. The existing pre-roll bound is 60 frames. Stale and duplicate requests cannot earn playback credit. The relay keeps ordinary listening and tap cancellation separate. Unscoped clients retain the previous server gate.

## Evidence limits

Lean covers abstract serial, age, eligibility, no-credit and release properties. The C++ replay checks exact actions against sealed decisions on 85 tracks. Mock sockets exercise two replacements and a follow-up, including delayed old output, retained speech and tap cancellation. The ESP32 test command FDSCOPE uses a simulated slot producer, the real adaptive Gateway tick and playout coordinator, worker queues and receipt path. The source supplies two synthetic reply segments and returns a cut one tick after each request. The input is the saved quiet-room badge PCM for 20 and 21. The series requires no losses, two acknowledged cuts per mixture and zero per control. Its 400 ms watchdog includes simulated coordination and cannot establish the 300 ms physical stop requirement.

The lab image disables network initialization, automatic inbox access and physical audio during replay. No production service changes are needed for this test. The next verification boundary is real authenticated network transport with a matching relay. A local replay cannot measure TLS load, actual Wi-Fi delay, physical speaker stops or model behavior.

## Recorded result

Both ESP32 builds passed. The staged classifier matched 34,000/34,000 frame actions. Lean, the host gateway and duplex checks, TypeScript and 44 local relay tests passed. [Badge replay evidence](evidence/wifi-scope-badge.json) records 400/400 classifier frames per lane, zero capture, TX or receipt losses, no AFE gaps, and zero control interruptions. Quiet 20 received simulated acknowledgements at 318.46 and 178.42 ms after speech arrival. Quiet 21 received them at 147.67 and 107.62 ms. All four requests were acknowledged once. This test passes the simulated integration criteria only.
