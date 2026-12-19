"""Offline byte comparison of the only possible fixture uplink."""
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from synthetic import DIGESTS, generate

root = Path(__file__).resolve().parent
fixtures = Path(sys.argv[1])
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    (work / 'prompts.hpp').write_text(generate(fixtures))
    binary = work / 'fixture'
    subprocess.run(['c++', '-std=c++17', '-I', work, root / 'test_synthetic.cpp', '-o', binary], check=True)
    actual = subprocess.check_output([binary])
    expected = bytearray()
    for key in DIGESTS:
        pcm = (fixtures / f'ask{key}.pcm').read_bytes()
        for x, in struct.iter_unpack('<h', pcm):
            expected.extend(struct.pack('<h', round(x/3)))
        expected.extend(bytes(-len(expected) % 960))
    if actual != expected:
        raise ValueError('Unrecognized fixture bytes')
    (work / 'ask1.pcm').write_bytes(b'wrong input')
    try:
        generate(work)
    except ValueError:
        pass
    else:
        raise AssertionError('Modified input accepted')
    print(f'{len(actual)//960} fixed frames verified, unknown commands and modified input rejected')
