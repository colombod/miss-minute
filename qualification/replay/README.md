# Offline two-stop replay

From the repository root, use Python with NumPy, Node 26 and installed backend dependencies. The first command requires no private data. The second requires the existing private fixture directory. Both run locally without a listening socket, speaker, serial device, paid API or deployment.

```sh
python3 -B qualification/replay/test_score.py
python3 -B qualification/replay/prepare.py /path/to/private-fixtures
```

[prepare.py](prepare.py) checks the measurement and rollback SHA-256 values, two prompt hashes, relay sources and [clip and wire hashes](expect.json). Use the existing directory structure with mm-duy/run/meter, live-qualified/release, timed-wifi and gate-c-voice. No private inputs belong in Git. A changed pin requires explicit review.

The temporary build removes provider clients, remote tools and retry paths. Only the fixture event source can feed liveConversation. A signed check request cannot start playback. Replay requires the full lab, scoped fd1, adaptive sparse IMA3 profile. The local virtual client exercises admission and packet handling in memory. It simulates badge selection, votes and electrical attenuation. It cannot certify physical latency or the classifier.

Four slots begin at 3, 15, 27 and 39 s. Each has 450 frames of 24 kHz mono PCM at 20 ms per frame, a three-frame buffering offset and a silent tail. The first two are uninterrupted controls. The launcher checks complete control receipts on the adapter side and the measured prefix and control envelope on the host side. It aligns the probes to 800 ms into clip 65 and 6,800 ms into clip 414. Only IDs 2 and 5 may be requested, in order.

[launch.py](launch.py) consumes the paired 824-byte sample records and returns prompt IDs to a host. It opens no devices. A physical transport must enforce the wall-clock deadline even if samples stop, send the meter stop signal when stop_due is true or on error, and validate the originating boot before passing final counters to Meter.end. Use the existing [acceptance checklist](../Acceptance.md).

The mic clock uses independent waveform correlation. Ambiguous peaks and offsets outside 80–120 ms fail. The [scorer](score.py) finds sustained low drive before consulting the mute record. It requires a matched active control, no premature fall, no rebound and the correct reply. The upper bound uses the right edge of a 10 ms quiet bin and subtracts the estimated onset less a 10 ms allowance. This allowance has synthetic validation only. A 300 ms bound fails.

The 51 s virtual run injects a 200 ms command delay and 20 ms output delay. Each synthetic upper bound is 240 ms. Negative runs cover missing or weak controls, ambiguous lead, extra mute, deadline, sequence, mic loss and a 60 ms command-to-output mismatch. The direct scoring tests include a coincident natural ending and exactly 300 ms.
