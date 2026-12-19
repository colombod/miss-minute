"""One fixed paired C++ replay. Uses archived labels and verifies all inputs first."""
from pathlib import Path
import numpy as np
import ctypes as ct
import hashlib,json
D=Path('.private/temporal-echo')
S=Path('experiments/temporal-echo')
E=Path('contracts/evidence')
Q=65536
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
def times(mask):return ((np.flatnonzero(mask)+1)*20).tolist()
def source(row,lane):return Path('.private')/row['source']/str(row['id'])/(lane+'.pcm')
def evaluate(row):
    events=row['mixed']['cuts']
    ds=[];censored=[]
    for j,t in enumerate(row['onsets']):
        a=next((x for x in events if t<=x<t+2000),None)
        mute=next((x for x in row['mixed']['mutes'] if 200+3600*j<=x<3800+3600*j),None)
        ds.append(None if a is None else a-t)
        censored.append(mute is not None and (a is None or a>mute))
    ok=len(events)==2 and not row['control']['cuts'] and all(x is not None and x<300 for x in ds) and not any(censored)
    return dict(delays=ds,censored=censored,ok=ok)

def reference(ids,raw):
    from collections import deque
    hist=deque(maxlen=50)
    win=deque(maxlen=3)
    latest=n=acc=0
    spent=False
    actions=[];evidence=[]
    for j,(id,frame) in enumerate(zip(ids,raw)):
        run=int(frame[4])
        if not id or id<latest:
            win.clear();n=acc=0
            actions.append(4 if run>=3 else 0)
            continue
        if id>latest:
            latest=id;spent=False
            hist.clear();win.clear();n=acc=0
        if spent:
            actions.append(3 if run>=3 else 0);continue
        if not run:n=acc=0
        win.append(frame)
        if len(win)<3:
            actions.append(0);continue
        r,p,b,d,_=np.sum(win,axis=0)
        b=int(np.ceil(b))
        ratio=min(65535*Q,int(r)*Q//b)
        if all(x[4]==0 for x in win) and p>=b:hist.append(ratio)
        if run<3 or any(x[4]==0 for x in win):
            actions.append(0);continue
        sim=min(Q,int(d)**2*Q//(int(r)*int(p))) if r*p else 0
        if n==400:n=acc=0
        n+=1;acc+=sim
        high=max(hist,default=0)
        route=0
        if r and sim*2<Q and acc*2<Q*n:route=1
        elif r>p and len(hist)>=19 and ratio>max(high,Q):route=2
        evidence.append([(j+1)*20,sim,acc,n,ratio,high,len(hist),int(r>p),route])
        spent=bool(route)
        actions.append(1 if spent else 2)
    return actions,evidence

def main():
    old=load(E/'echo-consistency.json')
    rows=old['rows']
    lib=D/'compare.dylib'
    files=[lib,E/'echo-consistency.json',Path('contracts/TemporalEcho.lean'),
           *[S/p for p in ['protocol.md','temporal.hpp','replay.cpp','test.cpp','check.sh','run.py']],
           Path('experiments/turn-guard/guard.hpp'),Path('experiments/residual/front.cpp'),
           Path('firmware/main/spectrum.hpp'),Path('.private/residual/weights.hpp'),
           Path('experiments/residual/residual.npz'),Path('experiments/paired-intent/detector.hpp')]
    seal={str(p):sha(p) for p in files}
    for p in ['.private/residual/weights.hpp','experiments/residual/residual.npz']:
        assert seal[p]==old['seal'][p]
    tracks=[(row,lane) for row in rows for lane in ['control','mixed'] if lane in row]
    assert len(tracks)==len({r[k]['sha'] for r,k in tracks})==77
    for r,k in tracks:
        f=source(r,k)
        assert f.stat().st_size==768000 and sha(f)==r[k]['sha']
    fn=ct.CDLL(str(lib)).compare
    fn.argtypes=[ct.c_void_p]*6;fn.restype=None
    dest=E/'temporal-echo.json'
    assert not dest.exists()
    with (D/'once.lock').open('x') as out:json.dump(seal,out)
    for row,lane in tracks:
        meta=row[lane]
        pcm=np.fromfile(source(row,lane),'<i2')
        assert hashlib.sha256(pcm.tobytes()).hexdigest()==meta['sha']
        ids=np.zeros(400,'u8')
        for n,lag in enumerate(meta['lags']):
            t=np.arange(400)*480-lag-4800-86400*n
            ids[(t>=0)&(t<86400)]=n+1
        before=np.zeros(400,'u1');after=before.copy()
        values=np.zeros((400,8),'u4');raw=np.zeros((400,5),'f8')
        fn(*(x.ctypes.data for x in [pcm,ids,before,after,values,raw]))
        with (D/(row['source']+str(row['id'])+lane+'.npz')).open('xb') as f:
            np.savez(f,ids=ids,raw=raw,before=before,after=after,values=values)
    audit=True
    for row,lane in tracks:
        meta=row[lane]
        with np.load(D/(row['source']+str(row['id'])+lane+'.npz')) as t:
            before,after,values,ids=t['before'],t['after'],t['values'],t['ids']
            actions,evidence=reference(ids,t['raw'])
            meta['cuts']=times(after==1)
            meta['evidence']=[[int(j+1)*20,*values[j].tolist()] for j in np.flatnonzero(values[:,2])]
            meta['verified']=times(before==1)==meta['baseline'] and actions==after.tolist() and evidence==meta['evidence']
            audit &= meta['verified']
            meta['responses']=ids[after==1].tolist()
            if lane=='mixed':
                row['cutsResult']=evaluate(row)
                row['cutsResult']['ok'] &= meta['responses']==[1,2]
                print(row['group'],row['id'],row['control']['cuts'],meta['cuts'],row['cutsResult']['ok'])
    passed=audit and all(not r['control']['cuts'] and (r['group'] not in ['offline','duplex','fit'] or r['cutsResult']['ok']) for r in rows)
    with dest.open('x') as out:json.dump(dict(seal=seal,passed=passed,audit=audit,rows=rows),out,indent=2,allow_nan=False)
    print('Gate',passed,'parity',audit)
if __name__=='__main__':main()
