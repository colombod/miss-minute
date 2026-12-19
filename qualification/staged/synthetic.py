"""Generate read-only audio constants from the five pinned Daniel fixtures only."""
import hashlib
from pathlib import Path
import struct
import sys

DIGESTS = {
    1: 'b3a6de91c8db04faceb207bf746a6df1575fa338fc60692981001950b472c162',
    2: '59d601b2e9ba21c35e15d5adf80e4b03c5ddf6ff00762a9d705289899468da64',
    4: '45c92ca9487750f63b93af14381fe97e7310d50231f2493c13a3cc7be9184b3c',
    5: '1cf92a2a2fe94692aed3015ad0d1311ebf430200104284a2f25305eb6f52293e',
    6: 'bf56e76028b6bb3ff2698d14c11d7c93bd3849cec2ccef0a8ca473c80eac702f',
}


def generate(directory):
    arrays = []
    for key, digest in DIGESTS.items():
        data = (directory / f'ask{key}.pcm').read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f'Unexpected prompt {key}')
        samples = [round(x/3) for x, in struct.iter_unpack('<h', data)]
        samples.extend([0] * (-len(samples) % 480))
        arrays.append(f'static constexpr int16_t prompt{key}[]={{')
        for n in range(0, len(samples), 24):
            arrays.append(','.join(map(str, samples[n:n+24])) + ',')
        arrays.append('};')
    return '\n'.join(arrays)+'\n'


if __name__ == '__main__':
    Path(sys.argv[2]).write_text(generate(Path(sys.argv[1])))
