"""One guarded replay from repo root. No hardware, training or network."""
import ctypes as ct
import json
from pathlib import Path
import re
import sys
import numpy as np

sys.path.insert(0,'experiments/badge-fit')
from alignment import read,sha,B

S=Path('experiments/turn-guard')
D=Path('.private/turn-guard')
E=Path('contracts/evidence')
dest=E/'turn-guard.json'
prior=json.loads((E/'residual-validation.json').read_text())
model=Path('experiments/residual/residual.npz')
header=Path('.private/residual/weights.hpp')
library=D/'stream.dylib'
assert not dest.exists() and sha(model)==prior['seal']['model']
arrays=dict(re.findall(r'float (\w+)\[\]=\{([^}]+)\}',header.read_text()))
with np.load(model) as params:
    assert set(arrays)==set(params.files)
    for k,v in params.items():
        raw=np.fromstring(arrays[k].replace('f','').strip().rstrip(','),sep=',',dtype='f')
        assert np.array_equal(raw,v.ravel())
lib=ct.CDLL(str(library))
lib.replay.argtypes=[ct.c_void_p]*4
lib.replay.restype=None
files=[model,header,library,E/'residual-validation.json',Path('experiments/badge-fit/prepare.py'),
       *[S/name for name in ['protocol.md','guard.hpp','stream.cpp','replay.py','check.sh','test.cpp']]]
seal={str(p):sha(p) for p in files}
for v in prior['rows']:
    for lane in ['control','mixed']:
        assert sha(B/str(v['id'])/(lane+'.pcm'))==v['hashes'][lane]
with (D/'replay.lock').open('x') as out:
    json.dump(seal,out)
def times(mask):
    return ((np.flatnonzero(mask)+1)*20).tolist()
def spans(mask):
    edges=np.flatnonzero(np.diff(np.r_[False,mask,False])).reshape(-1,2)
    return [[int(a+1)*20,int(b)*20] for a,b in edges]
rows=[]
for v in prior['rows']:
    row=dict(id=v['id'],valid=v['valid'])
    for lane in ['control','mixed']:
        pcm=read(v['id'],lane)
        assert pcm.shape==(192000,2) and pcm.flags.c_contiguous
        frame=np.arange(400)*480-v[lane]['refLag']
        ids=np.where((frame>=4800)&(frame<177600),1+(frame-4800)//86400,0).astype(np.uint64)
        raw=np.zeros(400,'u1')
        action=np.zeros_like(raw)
        lib.replay(*(x.ctypes.data for x in (pcm,ids,raw,action)))
        assert times(raw)==v[lane]['decisions'] and action.max()<=4
        row[lane]=dict(baseline=times(raw),decisions=times(action==1),
                       veto=spans(action==2),spent=spans(action==3),inactive=spans(action==4))
    starts=[e['onset'] for e in v['events']]
    events=row['mixed']['decisions']
    delays=[next((t-s for t in events if s<=t<s+2000),None) for s in starts]
    row.update(delays=delays,strict=v['valid'] and not row['control']['decisions'] and len(events)==2
               and all(d is not None and d<300 for d in delays))
    print(v['id'],row['strict'],events,row['control']['decisions'],delays,row['mixed']['veto'][:4])
    rows.append(row)
assert len(rows)==12
with dest.open('x') as out:
    json.dump(dict(seal=seal,rows=rows,passed=all(r['strict'] for r in rows)),out,indent=2)
    out.write('\n')
