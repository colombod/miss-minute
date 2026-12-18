"""One baseline comparison on the fresh, already muted device captures."""
import json,ctypes as ct,hashlib
from pathlib import Path
import numpy as np
E=Path('contracts/evidence')
D=Path('.private/response-scope')
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
lib=D/'compare.dylib'
assert sha(lib)==load(E/'response-scope.json')['seal'][str(lib)]
fn=ct.CDLL(str(lib)).compare
fn.argtypes=[ct.c_void_p]*4;fn.restype=None
rows=[]
for r in load(E/'response-scope-device.json')['rows']:
    for k,v in r['lanes'].items():
        p=D/str(r['id'])/(k+'.pcm')
        assert sha(p)==v['sha']
        data=np.fromfile(p,'<i2')
        ids=np.zeros(400,'u8');ids[10:190]=1;ids[190:370]=2
        act=np.zeros(400,'u1');raw=np.zeros((400,10),'f8')
        fn(*(x.ctypes.data for x in [data,ids,act,raw]))
        def cuts(x):return ((np.flatnonzero(x==1)+1)*20).tolist()
        row=dict(id=r['id'],lane=k,sha=v['sha'],device=[10*t for t in v['metrics']['FDCUTS'][1:] if t],
                 baseline=cuts(raw[:,8]),scoped=cuts(act))
        rows.append(row)
        print(row)
with (E/'response-scope-attribution.json').open('x') as out:json.dump(rows,out,indent=2)
