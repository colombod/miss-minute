"""One blank separator is legal only before an intact framed record."""
import re,time
def read_record(w,n):
    t=time.monotonic()
    raw=w.read_until(b'\n',256)
    if raw in (b'\n',b'\r\n'):
        print('separator at frame',n,flush=True)
        raw=w.read_until(b'\n',256)
    if re.fullmatch(rb'MMA1 (?:SAMPLE|FD[A-Z]+|CLOCK|GAPS|LINK|LIVELOW|METEREND) [0-9a-f ]+\r?\n',raw):
        return raw.strip()
    if not n and raw.startswith((b'MC Quantized vadnet1:',b'I (')) and raw.endswith(b'\n'):return b'banner'
    tag='timeout' if not raw else 'other'
    for k in (b'ESP-ROM',b'rst:',b'Guru Meditation',b'assert failed',b'Backtrace',b'Brownout',b'CORRUPT HEAP',b'***ERROR***',b'E (',b'W (',b'MMA1 READY'):
        if k in raw:tag=k.decode()
    if n:
        from panic import diagnose
        diagnose(w,raw)
    raise RuntimeError(f'framing {tag} bytes={len(raw)} frames={n} waitMs={int((time.monotonic()-t)*1000)}')
