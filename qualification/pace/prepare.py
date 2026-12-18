from pathlib import Path
import numpy as np,ctypes as ct,json,hashlib
B=Path('.private/pace')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
raw=Path('.private/live-history/reply.s16')
assert sha(raw)==json.loads(Path('contracts/evidence/wifi-live-history.json').read_text())['hashes']['reply.s16']
source=np.fromfile(raw,'<i2').astype(float)
x=np.concatenate([source[52*12000:61*12000],source[24*12000:33*12000]])
ref=np.interp(np.arange(432000)/2,np.arange(len(x)),x)
hist=Path('.private/flow-control')
y=np.fromfile(hist/'pair.pcm','<i2').reshape(-1,2).astype(float)
assert sha(hist/'pair.pcm')==json.loads((hist/'capture.json').read_text())['pair']
gain=np.std(np.r_[y[378*480:828*480,1],y[928*480:1378*480,1]])/np.std(np.concatenate([np.fromfile('.private/flow-wifi/%d.pcm'%i,'<i2') for i in [65,414]]).astype(float))
pcm=np.clip(np.rint(ref/gain),-32767,32767).astype('<i2')
for i,name in enumerate([65,414]):pcm[i*216000:(i+1)*216000].tofile(B/f'{name}.pcm')
# Reference replay uses only an independent room measurement, never substitutes for true mic.
from numpy.lib.stride_tricks import sliding_window_view
a,b=378*480,828*480
X=np.ascontiguousarray(sliding_window_view(y[a-383:b,1],384))
h=np.linalg.solve(X.T@X,X.T@np.roll(y[:,0],8)[a:b])
r=np.zeros(1403*480)
ids=np.zeros(1403,'<u8')
for i,s in enumerate([378,928]):
 r[s*480:(s+450)*480]=ref[i*216000:(i+1)*216000]
 ids[s:s+450]=i+1
m=np.roll(np.convolve(r,h[::-1])[:len(r)],-8)
pair=np.stack([m,r],axis=1).round().astype('<i2')
lib=ct.CDLL('.private/history-wifi/history-sim/host.dylib')
f=lib.check
f.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_void_p]
act,flags=np.zeros((2,len(ids)),'u1')
f(pair.ctypes.data,ids.ctypes.data,len(ids),act.ctypes.data,flags.ctypes.data)
summary=dict(source=sha(raw),gain=gain,peak=int(abs(pcm).max()),syntheticCuts=((np.flatnonzero(act==1)+1)*20).tolist(),proposals=int(np.count_nonzero(flags)))
print(summary)
(B/'offline.json').write_text(json.dumps(summary))
(B/'seal.json').write_text(json.dumps({str(p):sha(p) for p in B.glob('*.pcm')}))
