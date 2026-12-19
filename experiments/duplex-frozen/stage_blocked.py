"""One scheduling repair, with a byte-level host comparison against the sealed build."""
from pathlib import Path
import numpy as np
import json,ctypes as ct,subprocess,hashlib
D=Path('.private/duplex-frozen')
S=Path('experiments/duplex-frozen')
M=D/'target/main'
g=M/'residual/front.cpp'
assert g.read_bytes()==Path('experiments/residual/front.cpp').read_bytes()
src=g.read_text()
a=src.index('        for(int i=0;i<480;i++){\n            float echo=0;')
b=src.index('        std::memmove',a)
g.write_text(src[:a]+(S/'blocked.inc').read_text()+src[b:])
out=D/'blocked.dylib'
subprocess.run(['clang++','-std=c++17','-O3','-ffp-contract=off','-Wall','-Wextra','-Werror',
                '-dynamiclib','-I',M/'paired-intent','-I',M,M/'turn-guard/stream.cpp','-o',out],check=True)
original=Path('.private/turn-guard/stream.dylib')
assert hashlib.sha256(original.read_bytes()).hexdigest()==json.loads(Path('contracts/evidence/turn-guard.json').read_text())['seal'][str(original)]
libs=[ct.CDLL(str(f)) for f in [original,out]]
weights=np.load('experiments/residual/residual.npz')
h,gain=weights['coeff'],weights['floor_gain']
def trace(lib,pcm):
    lib.extract.argtypes=[ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_void_p]
    lib.extract.restype=lib.replay.restype=None
    lib.replay.argtypes=[ct.c_void_p]*4
    x=np.zeros((400,96),'f')
    lib.extract(pcm.ctypes.data,400,h.ctypes.data,gain.ctypes.data,x.ctypes.data)
    ids=np.repeat(np.array([1,2],dtype='u8'),200)
    baseline=np.zeros(400,'u1')
    act=np.zeros_like(baseline)
    lib.replay(*(a.ctypes.data for a in (pcm,ids,baseline,act)))
    return x.tobytes()+baseline.tobytes()+act.tobytes()
for i in range(13,25):
    root=Path('.private/drive-recapture' if i in (19,21) else '.private/badge-fit')
    for lane in ['control','mixed']:
        raw=np.fromfile(root/str(i)/(lane+'.pcm'),'<i2')
        assert len(raw)==384000
        assert trace(libs[0],raw)==trace(libs[1],raw)
print('Host parity: 9600 frames, 921600 input features, baseline and guarded actions identical')
