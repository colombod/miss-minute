"""Cross-check codec reference against the independent ordered speech bank."""
import argparse
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def compare(samples, bank, last):
    # The electrical monitor samples every other word of the 24 kHz DAC.
    # Scan all possible offsets, without using the expected response timing.
    x = np.asarray(samples, dtype=float)
    size = 1 << (len(x) + 9000 - 1).bit_length()
    if len(x) < 9000 or len(x) > 12000 * 155 or not 1 <= last <= len(bank):
        raise ValueError('Invalid reference duration or target')
    spectrum = np.fft.rfft(x, size)
    power = np.cumsum(np.r_[0., x*x])
    energy = np.maximum(1., power[9000:] - power[:-9000])
    rows = []
    for i, token in enumerate(bank[:last], 1):
        template = token[:18000:2].astype(float)
        corr = np.fft.irfft(spectrum * np.fft.rfft(template, size).conj(), size)
        score = corr[:len(energy)] / np.sqrt(energy * (template @ template))
        at = int(np.argmax(score))
        # Look for another occurrence outside the word and its shoulders.
        other = max(score[:max(0,at-9000)].max(initial=0), score[at+9000:].max(initial=0))
        rows.append(dict(number=i, startMs=round(at/12, 2),
                         correlation=round(float(score[at]), 4), otherPeak=round(float(other), 4)))
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('target', type=int)
    args = parser.parse_args()
    words = np.fromfile(ROOT/'backend/lib/numerals.pcm', '<i2').reshape(99, 24000)
    result = compare(np.fromfile(args.reference, '<i2'), words, args.target)
    print(json.dumps(result, indent=2))
