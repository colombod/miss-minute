# How to inspect the voice experiments

Run commands from the repository root. Start with the [local report](../../contracts/evidence/voice-interruptions.html). Opening that file makes no network requests. It contains timing and counts, with no audio, transcripts or credentials.

The [export notes](../../contracts/evidence/README.md) identify the archived source snapshots and the historical qualification outcome. See [the release report](https://github.com/colombod/miss-minute/blob/ab9193da23dbb94b930c55b67dbe29ba6d77032a/docs/delivery.md) for production results.

## Check the results without running a detector

```sh
python3 experiments/neural-overlap/verify_evidence.py
python3 experiments/neural-overlap/ledger.py
```

These use only the Python 3.11+ standard library. The verifier checks the frozen source digests, model hash, paired controls, deadlines, decision and word counts, playback receipt order and the data embedded in the interactive report. It reports separately that the acoustic qualification failed. The original captured ledgers can contain absolute source paths. The verifier resolves those paths relative to this checkout. Generated reports do not replace the original ledgers.

With the original private assets still present, add `--private` to verify local source recordings, libraries, guard files and the separation between training and test speaker IDs. Use `python3 experiments/neural-overlap/dashboard.py` to regenerate the derived report. No audio decoding, model training, provider calls or device interaction is involved.

## Recheck code on the original Mac

These commands exercise synthetic inputs and formal properties only. All workers run locally. No client secret is needed.

```sh
d=.private/neural-overlap
s=experiments/neural-overlap
"$d/run" "$s/bootstrap.py" --check --lists
"$d/run" "$s/test_stream.py"
node "$s/online_check.mjs"
node "$s/session_test.mjs"
.private/lean-4.36.0-darwin_aarch64/bin/lean -DwarningAsError=true contracts/NeuralCapture.lean
.private/lean-4.36.0-darwin_aarch64/bin/lean -DwarningAsError=true contracts/Attribution.lean
sh experiments/paired-intent/check.sh
```

The two Lean modules check control properties given input decisions. They say nothing about whether a speaker was present. A build for Xtensa establishes static size and compilation. It cannot provide target wall-clock performance. The embedded checks use a local ESP-IDF 5.5.4 Docker image with network disabled and no connected device.

## Fresh workspace

The public release inputs are pinned by commit or SHA-256. A fresh setup needs internet access to acquire dependencies. Once cached, model execution is local. The runtime installer targets Apple Silicon macOS. It does not install firmware.

* Use the repository's backend lockfile and dependencies, including @ricky0123/vad-node 0.0.3. The worker reads its Silero ONNX file. The original Node version was 26.5.0. Use Python 3.14 and [the pinned packages](requirements.txt) for the separator. Set FRONT_PYTHON to the absolute path of that environment's Python interpreter for the Node checks. The optional word diagnostics require a local faster-whisper small model and explicitly request local files only.
* Run `python3 experiments/neural-overlap/bootstrap.py` to download and verify Temurin 21, the JavaCPP and TensorFlow Lite bindings, and the two [DTLN-AEC weights](https://github.com/breizhn/DTLN-aec/tree/9d24e128b4f409db18227b8babb343016625921f). The script compiles both Java entry points in the private directory. Use `--lists` only if public AEC recording indexes are needed. The public [AEC repository](https://github.com/microsoft/AEC-Challenge) and [Speech Commands checksums](https://github.com/tensorflow/datasets/blob/master/tensorflow_datasets/datasets/speech_commands/checksums.tsv) identify the source corpora. The qualification pins the byte digests of inputs. Public copies can drift.
* On a fresh checkout, `sh experiments/neural-overlap/build_capture.sh` builds and sanitizes the C++ encoder with Clang and cross-compiles it with the local IDF image. The original qualification already retains that executable. Keep it intact for digest validation.
* For the local classifier, use Python 3.12 and [its separate requirements](../paired-intent/requirements.txt). Set FIT_PYTHON to the path of that environment's Python interpreter. Run `sh experiments/paired-intent/build_host.sh` to export the saved weights and compile the local reader. No retraining is needed. See [the ADC reader documentation](../paired-intent/README.md).
* The optional CLI `capture.py` accepts four-channel signed little-endian 24 kHz raw audio with the electrical reference, microphone 1, unused slot and microphone 2. It processes an existing file locally and prints event times. It writes no waveform unless the user supplies a new path via `--pcm`. Neither reader can determine the elapsed time until a physical speaker stops.

Private synthesized audio from prior Gate C work, the local tool environments and the exact binary outputs are not in the shared experiment directories. The scripts use an exclusive start marker or an exclusive result file to protect the scored experiments. Do not remove those guards to re-score. The source and raw trial ledgers are available for inspection. This setup supports independent code checks and new local file inspection. It does not recreate private inputs, the original clocks or hardware measurements.
