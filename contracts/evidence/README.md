# Historical measurements

These are development records. Some experiments failed, and their original outcomes are retained. The [0.7.13 acceptance report](https://github.com/colombod/miss-minute/blob/ab9193da23dbb94b930c55b67dbe29ba6d77032a/docs/delivery.md) and [physical microphone record](../../qualification/results/microphone-3.json) describe the earlier scripted run.

* [Speech and playback controls](voice-interruptions.html) compare several candidate detectors. Download the file and open it locally to explore its tables.
* [Acoustic history](../AcousticHistory.html) shows the residual energy before and after speech began in seven difficult cases.
* [Experiment verification](../../experiments/neural-overlap/verification.md) explains the paired controls and acceptance arithmetic. Run `python3 -B experiments/neural-overlap/verify_evidence.py` from the repository root with Python 3.11 or newer. The final message preserves the failed historical acoustic gate.

The export uses repository-relative paths and substitutes stable local labels for historical boot and notification identifiers. The original source SHA-256 values for three files that have since changed are verified against byte-identical [historical snapshots](../../experiments/neural-overlap/frozen/). They are excluded from the firmware and gateway builds. In paired-score.json the digest for paired-fit.json tracks the exported copy with relative paths. The original digest is preserved under `originalHashes`. The fitted arrays are in the corresponding experiment folders. Raw microphone recordings, signing material, private fixtures and device backups remain local.
