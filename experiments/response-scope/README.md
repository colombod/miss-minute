# Response-scoped classifier state

The [single candidate](protocol.md) changes the lifetime of the frozen GRU state. [Classifier](scope.hpp) keeps first-response warm-up and clears history before a subsequent response unless a positive score streak is in progress. A carried streak ends on the first below-threshold frame. The [stream](stream.cpp) continues updating the FIR across responses. Only the isolated USB test image uses the new entry point.

[Lean](../../contracts/ResponseScope.lean) checks an abstract boundary and completion step, including inactive and repeated IDs, monotone IDs, first warm-up, clearing, continuity and deferred release. The token for memory abstracts the hidden vector. This does not prove speech recognition, real-time scheduling or numerical equivalence. The C++ checks run under address and undefined behavior sanitizers. The Python audit checks state transitions, guard parity and baseline cuts across 34,000 frames.

## Offline pass

[Ledger](../../contracts/evidence/response-scope.json) includes 85 distinct tracks. All 41 clean controls were silent. All 74 gated interruption decisions across 37 mixtures fell inside the original delay and recorded mute limits. The other three clean mixtures were diagnostics. The four competing-speech tracks remained vulnerable to outside voices. In the clean recordings, the only changed cut was on quiet 21 second, recovered at 67.625 ms. Quiet 20 first remained at 298.46 ms. The eight newer recordings use nominal response IDs because per-frame IDs were unavailable.

## Physical qualification incomplete

[One physical test](../../contracts/evidence/response-scope-device.json) on badge 11101 with the existing fixtures, volume 80 and Mac output 88 processed all 1,600 detector frames. Both controls had zero cuts and zero mutes. The upper bound uses the end of the first low electrical output bin, sustained for 100 ms and cross-checked against microphone attenuation. It is not a calibrated sound pressure measurement.

| Event | Decision ms | Stop upper bound ms | Minimum drive ratio | Qualified |
|---|---:|---:|---:|---|
| 20 first | 146.1 | 196.1 | .090 | No |
| 20 second | 86.1 | 126.1 | .059 | No |
| 21 first | 84.3 | 124.3 | .535 | Yes |
| 21 second | 64.3 | 144.3 | .509 | Yes |

The strict minimum drive ratio is above .10 throughout the test window. Both 20 events showed attenuation but playback dipped too low for credit. No retry. [Same-audio comparison](../../contracts/evidence/response-scope-attribution.json) reproduced the device decisions with both classifiers. The earlier recorded miss establishes a regression improvement. The fresh test alone cannot attribute the successful stops to resetting state. No live Wi-Fi conversation was tested.

Use python3 experiments/response-scope/verify.py to check the sealed archive without re-running inference. The private recordings and comparison library are required. The initial check script and replay are locked after the one pass.
