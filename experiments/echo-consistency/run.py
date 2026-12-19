"""One simultaneous old/new evaluation. No access to hardware or fitting code."""
from pathlib import Path
import ctypes as ct
import sys,json,hashlib
import numpy as np
sys.path.insert(0,'experiments/badge-fit')
from alignment import labels,sha,match
S=Path('experiments/echo-consistency')
D=Path('.private/echo-consistency')
E=Path('contracts/evidence')
def load(name):return json.loads((E/(name+'.json')).read_text())
def times(mask):return ((np.flatnonzero(mask)+1)*20).tolist()
def tracks():
    original=load('badge-fit')['training']+load('badge-validation')['rows']
    guarded={r['id']:r for r in load('turn-guard')['rows']}
    captures={(r['id'],r['condition']):r['digest'] for r in load('badge-captures')['captures']}
    for row in [labels(0)]+original:
        i=row['id']
        group='sync' if not i else 'fit' if i<=12 else 'superseded' if i in (19,21) else 'offline'
        assert all(row['hashes'][k]==captures[i,k] for k in ('control','mixed'))
        yield 'badge-fit',group,row,guarded.get(i)
    for row in load('drive-recapture')['rows']:
        yield 'drive-recapture','offline',row,row
    for row in load('duplex-frozen')['rows']:
        yield 'duplex-frozen','duplex' if row['events'] else 'partial',row,None

def manifest():
    rows=[]
    for src,group,r,old in tracks():
        i=r['id']
        pair=dict(group=group,source=src,id=i,onsets=[e['onset'] for e in r['events']])
        for lane in ['control','mixed']:
            path=Path('.private')/src/str(i)/(lane+'.pcm')
            if group=='partial' and lane=='mixed':
                assert not path.exists()
                continue
            digest=r['lanes'][lane]['sha'] if 'lanes' in r else r['hashes'][lane]
            assert sha(path)==digest and path.stat().st_size==768000
            previous=None
            mutes=[]
            if group=='duplex':
                lags=[v['ctrlLag' if lane=='control' else 'mixLag'] for v in r['events']]
                m=r['lanes'][lane]['metrics']
                previous=[t*10 for t in m['FDCUTS'][1:] if t]
                mutes=[t*10 for t in m['FDMUTES'][1:] if t]
            elif group=='partial':
                pcm=np.fromfile(path,'<i2').reshape(-1,2)
                srcpcm=np.fromfile(path.parent/'ref.pcm','<i2')
                lags=[int(match(pcm[:,1],srcpcm[:144000]).argmax())]*2
            else:
                lags=[r[lane]['refLag']]*2
                if old:previous=old[lane]['decisions']
                if group in ['fit','offline']:assert r['valid']
            pair[lane]=dict(sha=digest,lags=lags,prior=previous,mutes=mutes)
        rows.append(pair)
    assert len({r[k]['sha'] for r in rows for k in ('control','mixed') if k in r})==77
    return rows

def trace(fn,row,lane):
    meta=row[lane]
    path=Path('.private')/row['source']/str(row['id'])/(lane+'.pcm')
    pcm=np.fromfile(path,'<i2')
    assert hashlib.sha256(pcm.tobytes()).hexdigest()==meta['sha']
    ids=np.zeros(400,'u8')
    for n,lag in enumerate(meta['lags']):
        t=np.arange(400)*480-lag-4800-86400*n
        ids[(t>=0)&(t<86400)]=n+1
    old=np.zeros(400,'u1')
    now=np.zeros_like(old)
    values=np.zeros((400,4),'u8')
    raw=np.zeros((400,7),'f8')
    fn(*(a.ctypes.data for a in (pcm,ids,old,now,values,raw)))
    assert np.isfinite(raw).all() and max(now)<=4
    meta.update(baseline=times(old==1),cuts=times(now==1),evidence=[])
    if meta['prior'] is not None:assert meta['baseline']==meta['prior'],(path,meta)
    for j in np.flatnonzero((now==1)|(now==2)):
        r,b,w,s=map(int,values[j])
        assert r<=96*65535**2 and 0<b<=96*600000**2 and max(s,w)<=65536
        assert (r*(65536-w)>b*(65536+s))==bool(now[j]==1)
        rr,bb,p,d,x,y,z=raw[j-2:j+1].sum(axis=0)
        assert r==rr and b==np.ceil(bb)
        assert abs(s/65536-(d*d/(rr*p) if rr*p else 0))<=1/65536+1e-10
        assert abs(w/65536-(z*z/(x*y) if x*y else 0))<=1/65536+1e-10
        meta['evidence'].append([int(j+1)*20,r,b,w,s])

def evaluate(row):
    for k in ['baseline','cuts']:
        if 'mixed' not in row:continue
        cuts=row['mixed'][k]
        delays=[];censored=[]
        for j,t in enumerate(row['onsets']):
            a=next((x for x in cuts if t<=x<t+2000),None)
            mute=next((x for x in row['mixed']['mutes'] if 200+3600*j<=x<3800+3600*j),None)
            delays.append(None if a is None else a-t)
            censored.append(mute is not None and (a is None or a>mute))
        ok=len(cuts)==2 and not row['control'][k] and all(x is not None and x<300 for x in delays) and not any(censored)
        row[k+'Result']=dict(delays=delays,censored=censored,ok=ok)

if __name__=='__main__':
    rows=manifest()
    header=Path('.private/residual/weights.hpp')
    assert sha(header)==load('turn-guard')['seal'][str(header)]
    assert sha('experiments/residual/residual.npz')==load('residual-fit')['model']
    lib=D/'compare.dylib'
    fn=ct.CDLL(str(lib)).compare
    fn.argtypes=[ct.c_void_p]*6
    fn.restype=None
    files=[header,lib,Path('contracts/EchoConsistency.lean'),Path('experiments/residual/residual.npz'),
           *[S/p for p in ['protocol.md','check.hpp','replay.cpp','test.cpp','check.sh','run.py']]]
    seal={str(p):sha(p) for p in files}
    out=E/'echo-consistency.json'
    assert not out.exists()
    with (D/'once.lock').open('x') as f:json.dump(dict(seal=seal,inputs=rows),f)
    with (D/'rows.jsonl').open('x') as log:
        for row in rows:
            for lane in ['control','mixed']:
                if lane in row:trace(fn,row,lane)
            evaluate(row)
            print(json.dumps(row),file=log,flush=True)
            print(row['group'],row['id'],row['control']['cuts'],row.get('mixed',{}).get('cuts'),row.get('cutsResult',{}).get('ok'))
    passed=all(not r['control']['cuts'] and (r['group'] not in ['offline','duplex','fit'] or r['cutsResult']['ok']) for r in rows)
    with out.open('x') as f:json.dump(dict(seal=seal,passed=passed,rows=rows),f,indent=2,allow_nan=False)
    print('Gate',passed)
