# Miss Minute · local speech attribution

**Offline qualification failed. Do not deploy this model.** The portable detector can run as an experiment on recorded audio. Nothing links it into the installed firmware. The data show that the classifier confuses real room echoes with people talking.

[Review the trials](../../contracts/evidence/voice-interruptions.html) · [Frozen contract](contract.md) · [Scoring rules](score-plan.md) · [Fit](../../contracts/evidence/paired-fit.json) · [Recordings and results](../../contracts/evidence/paired-score.json)

## What is new

The microphone alone cannot tell whether the badge is hearing itself. The speaker reference is available at the same time as both microphones. A classifier can use the relationship between the two signals to estimate whether new speech is present. The [Microsoft double-talk study](https://jay-stokes.github.io/files/doubletalkIwaenc2007.pdf) describes per-frequency speech discrimination. [Amazon's work on implicit echo cancellation](https://arxiv.org/abs/2111.10639) directly conditions classification on the playback signal. They also collected playback and real user commands on the target device. Neither paper validates this model.

The [firmware spectrum](../../firmware/main/spectrum.hpp) already packs the two real signals into one FFT. For each 20 ms frame, the prototype takes the lowest 32 bands of each channel, a piecewise-linear approximation of log amplitude, and the 32 channel differences. Its 48-unit gated recurrent network produces one score per frame. An event requires three consecutive scores at least 0.85. It rearms after 55 frames without further sustained support. The network has no user identity information. Speech from someone else is a real risk.

The [compiled implementation](detector.hpp) consumes the spectrum immediately after measurement. It needs one detector instance per continuous stream. Clear it on a new stream or discontinuity. A reply change alone is not a new sample clock. The offline dialogue uses this decision alongside the host separator's waveform. A private sequence-numbered file carries the simulated sensor decision between isolated local processes. It provides neither authentication nor wireless transport. No external service is contacted.

## One fit

The [Speech Commands v2](https://arxiv.org/abs/1804.03209) data are by Pete Warden and contributors, distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [public archive](https://storage.googleapis.com/download.tensorflow.org/data/speech_commands_v0.02.tar.gz) was verified against the [TensorFlow Datasets checksums](https://github.com/tensorflow/datasets/blob/master/tensorflow_datasets/datasets/speech_commands/checksums.tsv). The training script excludes 506 test and validation IDs. It takes 8,192 spoken words from 1,805 other IDs. No voice from the evaluation corpus or personal recording is used for fitting.

24,576 simulated scenes cover 3,686,400 frames. Active near-channel energy above an absolute floor and the synthesized ambient noise provides the labels. This is a proxy for human speech activity. The generator mixes echo, direct voice, distortion, changing room responses, fan noise, knocks and transient tones. Sixteen epochs, one seed, no candidate selection. Only the [final learned weights](adc-gru.npz) are included. The archive is numeric NumPy data with pickle loading disabled. Changes to source recordings were made only for private training and testing. Neither source recordings nor transcripts are distributed.

## Results

| Input | Strict two-interruption sessions | Matched controls with an event |
| --- | ---: | ---: |
| Simulated direct path and early reflections | 13 / 30 | 0 / 30 |
| Added 73 ms reflection and fan | 1 / 30 | 17 / 30 |
| Same model of room with an impact | 4 / 30 | 22 / 30 |
| Recorded room, independent human voice added | 2 / 90 | 83 / 90 |

The three simulated groups use different speakers and recordings. Their differences cannot be attributed to one acoustic variable. For real room recordings, the first four seconds estimate the lag of digital playback. That is an imperfect proxy for a synchronous electrical reference. Even the quartile with the highest correlation had 22 of 23 controls fire. One recorded trial lacked a valid overlap placement and remains in the denominator. The 89 valid rooms produced 31 decisions under 300 ms, 41 late and 106 missing across 178 intended interruptions. Only seven fast events occurred in sessions without control or extra decisions. A separate set of 92 recordings of people actually speaking during playback had a new event coinciding with active playback in the final third in 31 cases. Human onset times are unknown in those files.

The [dialogue](../../contracts/evidence/paired-dialogue.json) received all seven prompts in order. The first and second interruptions were detected in 220 ms on the sample clock. The simulated queue applied each cut at 300 ms. The second interrupted number restarted. Its [receipt audit](../../contracts/evidence/paired-receipts.json) accounts for both instances of fourteen. This fails the strict latency and continuity requirements. The single simple room control produced no events. Its success cannot outweigh failures on the independent recordings.

## Size and checks

* Exactly 21,073 learned float32 parameters. The ESP32-S3 object produced by IDF 5.5.4 contains 85,168 bytes of text and read-only data plus 208 bytes of persistent state. The spectrum object occupies 8,800 bytes in the host build and is shared with the existing path. The target compiler reports 640 bytes in the observation frame and 32 in its wrapper. These exclude called runtime functions, the rest of the firmware and interrupts.
* Numerical parity passed on 6,400 synthetic frames with maximum absolute score error below 0.0000005. Address and undefined behavior sanitizers passed 2,000 more frames. The model uses about 1.04 million dense multiply-accumulates per second plus activation functions and feature extraction. There are no badge cycle, heap, Wi-Fi, battery or acoustic measurements for this model.
* [Lean](../../contracts/Attribution.lean) checks consecutive support, rearm and the timing inequality. It cannot prove the bit supplied by the classifier is correct. The classifier was exercised on the host. The Xtensa object was compiled only.

## Local use

On an Apple Silicon Mac with Clang, run from the project root. The current workspace has a private Python launcher. A clean checkout can set FIT_PYTHON to a Python 3.12 environment with the packages in requirements.txt. The CPU inference library requires only NumPy and SciPy. A parity check also uses PyTorch and the cached ESP-IDF image.

```sh
sh experiments/paired-intent/build_host.sh
sh experiments/paired-intent/check.sh
.private/paired-intent/run experiments/paired-intent/inspect_adc.py --help
```

The reader accepts raw signed little-endian 24 kHz samples or a PCM WAV. The default order matches FDCAPTURE with microphone then electrical reference. Four-slot recordings use `--tdm` with reference, left microphone, unused, right microphone. The paired test option requires a sample-identical speaker reference and independently labeled onsets. Without a control it prints events only. There is no live device access. Do not interpret events as physical stops.

The fit and qualification runners are single-use and retain their failure evidence. The training archive, working data and exact local build are private. The model can be exported directly without refitting. On a fresh machine, compiled artifact digests may differ. Public ledgers can be checked with `python3 experiments/neural-overlap/ledger.py` without downloaded recordings or model execution.
