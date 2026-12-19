"""One local replay of only the supplemental captures. No weight export or fitting."""
from arrival import B,labels,read,sha,near
from pathlib import Path
import numpy as np
import ctypes as ct
import json

S=Path('experiments/drive-recapture')
E=Path('contracts/evidence')
P=Path('.private/badge-fit')
old=E/'turn-guard.json'
prior=json.loads(old.read_text())
output=E/'drive-recapture.json'
library=Path('.private/turn-guard/stream.dylib')

def check():
    assert not output.exists() and (B/'complete').is_file()
    assert [r['id'] for r in prior['rows'] if not r['strict']]==[19,21]
    assert all(r['strict']==r['valid'] for r in prior['rows'])
    assert sha(library)==prior['seal'][str(library)]
    params='experiments/residual/residual.npz'
    assert sha(params)==prior['seal'][params]
    original=Path('experiments/badge-fit/alignment.py').read_text().split('if __name__')[0]
    assert (S/'arrival.py').read_text()==original.replace('.private/badge-fit','.private/drive-recapture').replace('labels(i)','labels(i,starts)').replace('for start in [36000,122400]:','for start in starts:')
    plan=json.loads((B/'plan.json').read_text())
    assert [r['id'] for r in plan]==[19,21]
    rows=[]
    for item in plan:
        i=item['id']
        sub=B/str(i)
        assert sha(sub/'ref.pcm')==item['speaker']==sha(P/str(i)/'ref.pcm')
        assert sha(sub/'near.wav')==item['external']
        assert sha(P/str(i)/'near.wav')==item['original']
        start,second=item['starts']
        assert second-start==86400 and 24000<=start<=45600
        import wave
        with wave.open(str(P/str(i)/'near.wav'),'rb') as f:
            signal=np.frombuffer(f.readframes(f.getnframes()),'<i2')
        assert np.array_equal(near(i),np.roll(signal,start-36000))
        row=labels(i,item['starts'])
        row['fixture']=item
        for lane in ['control','mixed']:
            record=json.loads((sub/(lane+'.json')).read_text())
            m=record['metrics']
            assert record['command']=='FDCAPTURE' and record['input_sha256']==item['speaker']
            assert record['frames']==400 and m['FDLOSS']==[0,0,0] and m['FDAFE'][1]==0
            assert max(m['FDLEVEL'][:2])<32760 and m['FDRUN'][0]>=800 and m['FDRUN'][1]>=398
            row[lane]['metrics']={k:m[k] for k in ('FDLEVEL','FDRUN','FDLOSS','FDAFE')}
        print(i,'drive',[e['drive'] for e in row['events']],'valid',row['valid'])
        rows.append(row)
    assert len({d for r in rows for d in r['hashes'].values()})==4
    return rows

def score(rows):
    lib=ct.CDLL(str(library))
    lib.replay.argtypes=[ct.c_void_p]*4
    lib.replay.restype=None
    for row in rows:
        for lane in ('control','mixed'):
            pcm=read(row['id'],lane)
            assert sha(B/str(row['id'])/(lane+'.pcm'))==row['hashes'][lane]
            frame=np.arange(400)*480-row[lane]['refLag']
            ids=np.where((frame>=4800)&(frame<177600),1+(frame-4800)//86400,0).astype(np.uint64)
            raw=np.zeros(400,'u1')
            action=np.zeros_like(raw)
            lib.replay(*(x.ctypes.data for x in (pcm,ids,raw,action)))
            assert action.max()<=4
            row[lane]['decisions']=((np.flatnonzero(action==1)+1)*20).tolist()
            row[lane]['actions']=action.tolist()
        events=row['mixed']['decisions']
        starts=[e['onset'] for e in row['events']]
        ds=[next((t-s for t in events if s<=t<s+2000),None) for s in starts]
        row.update(delays=ds,strict=row['valid'] and not row['control']['decisions'] and len(events)==2
                  and all(d is not None and d<300 for d in ds))
        print(row['id'],row['strict'],ds,events,row['control']['decisions'])

if __name__=='__main__':
    rows=check()
    seal={str(p):sha(p) for p in [old,library,B/'plan.json',*sorted(S.glob('*.py')),S/'protocol.md']}
    with (B/'evaluation.lock').open('x') as out:json.dump(dict(seal=seal,inputs=rows),out)
    if all(r['valid'] for r in rows):score(rows)
    passed=all(r.get('strict',False) for r in rows)
    with output.open('x') as out:json.dump(dict(seal=seal,rows=rows,passed=passed),out,indent=2)
    print('supplemented gate',passed)
