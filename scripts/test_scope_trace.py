"""Offline serial framing check. No hardware, audio or network."""
import io,struct,zlib
from gate_d import read_trace

frame=struct.pack('<6If4B',20,30,1,0,3,105,0.875,1,2,0,0)
raw=frame*2400
header=[str(len(raw)),format(zlib.crc32(raw),'08x')]
wire=io.BytesIO(raw+b'MMA1 MUTES')
rows=read_trace(wire,header)
assert len(rows)==2400 and rows[-1]==(20,30,1,0,3,105,.875,1,2,0,0)
assert wire.read()==b'MMA1 MUTES'
for bad in (raw[:-1],bytes(len(raw))):
    try: read_trace(io.BytesIO(bad),header)
    except RuntimeError: pass
    else: raise AssertionError('Accepted malformed trace')
print('Trace framing, CRC and truncation checks passed')
