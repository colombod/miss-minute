"""Offline production asset generator. Requires Kokoro ONNX 0.6.1 and NumPy."""
import hashlib
from pathlib import Path
import sys
import numpy as np
from kokoro_onnx import Kokoro

small = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
tens = 'zero ten twenty thirty forty fifty sixty seventy eighty ninety'.split()


def word(n):
    if n < 20:
        return small[n]
    return tens[n // 10] + ('-' + small[n % 10] if n % 10 else '')


def checked(name, sha):
    if hashlib.sha256(Path(name).read_bytes()).hexdigest() != sha:
        raise ValueError('Unexpected asset ' + name)
    return name


def generate():
    model = Kokoro(checked('kokoro-v1.0.onnx', '7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5'),
                   checked('voices-v1.0.bin', 'bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d'))
    # Fixed offsets permit random access and pacing without an inference dependency.
    result = np.zeros((99, 24000), dtype='<i2')
    for n in range(1, 100):
        x, rate = model.create(word(n).capitalize() + '.', voice='af_heart', speed=1.07, lang='en-us')
        if rate != 24000 or not np.isfinite(x).all():
            raise ValueError('Invalid synthesis')
        active = np.flatnonzero(abs(x) > np.max(abs(x)) * 0.008)
        x = x[max(0, active[0]-240):active[-1]+480]
        if len(x) < 4000:
            raise ValueError(f'Short numeral {n}')
        if len(x) > 18000:
            x = np.interp(np.linspace(0, len(x)-1, 18000), np.arange(len(x)), x)
        result[n-1, :len(x)] = np.rint(22000*np.tanh(x * 3200 / (np.std(x)*22000)))
        print(n, len(x), flush=True)
    return result.tobytes()


if __name__ == '__main__':
    data = generate()
    Path(sys.argv[1]).write_bytes(data)
    print(hashlib.sha256(data).hexdigest())
