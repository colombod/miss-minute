"""Diagnostic join only. Use archived acoustic features, never run inference."""
import hashlib,json,math,statistics
from pathlib import Path
import numpy as np
E=Path('contracts/evidence')
load=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
d=load(E/'acoustic-history.json')
assert d['seal']==load(Path('.private/acoustic-history/protocol.lock'))
for f,h in d['seal'].items():assert sha(f)==h
for r in d['rows']:assert sha(r['path'])==r['sha']
assert len(set(r['sha'] for r in d['rows']))==90 and d['frames']==37003
old=load(E/'harmonic-time.json')
archive=load(E/'response-scope.json')['rows']
def mask(x):
    return sum(1<<i for i,b in enumerate((x['strong']>=2,x['moderate']>=2,
        x['residual']>.5,x['reference']>.5,x['concentration']>=.9)) if b)
def measurements(p):
    folder,num=p.parts[1:3]
    x=next(a for a in archive if a['source']==folder and a['id']==int(num))[p.stem]
    npz=Path('.private/response-scope')/(folder+num+p.stem+'.npz')
    assert sha(npz)==x['trace'] and sha(p)==x['sha']
    with np.load(npz) as a:raw=a['raw']
    signal=np.fromfile(p,'<i2').astype(float).reshape(-1,2)
    z=[min(65535*65536,int(v[0])*65536//math.ceil(v[2]))/65536 for v in raw]
    def at(j):
        s=sorted(z[j-17:j-2])
        return dict(z=z[j],fence=max(1,(5*s[11]-3*s[3])/2),run=int(raw[j,4]),
            residual=int(raw[j,0]),prediction=int(raw[j,1]),
            reference=float(np.mean(signal[j*480:j*480+480,1]**2)**.5))
    return signal[:,1],at
echo=set(map(mask,old['rows'][-1]['opportunities']))
out=[]
for r in old['rows']:
    if r['lane']!='mixed' or r['group'] not in ['fit','offline','duplex','quiet','device']:continue
    for i,e in enumerate(r['events'],1):
        choices=[v for v in r['eligible'] if v['id']==i and 0<=v['at']-e['onset']<300 and (not e['mute'] or v['at']<=e['mute'])]
        if not all(mask(v) in echo for v in choices):continue
        row=next(a for a in d['rows'] if a['sha']==r['sha'])
        p=Path(r['path'])
        a,ma=measurements(p);b,mb=measurements(p.with_name('control.pcm'))
        j=int(e['onset']*24)
        cc=np.fft.irfft(np.fft.rfft(a[j-12000:j],32768)*np.fft.rfft(b[j-12000:j],32768).conj(),32768)
        shift=int(np.argmax(abs(np.r_[cc[-480:],cc[:481]])))-480
        delta=round(shift/480)
        pts=[]
        for t in range(int((e['onset']-300)//20)*20+20,choices[-1]['at']+1,20):
            idx=t//20-1
            pts.append(dict(at=t,mixed=ma(idx),control=mb(idx-delta)))
        def report(k):
            t=choices[0]['at']
            z0=statistics.median(v[k]['z'] for v in pts if v['at']<=e['onset'])
            z1=statistics.median(v[k]['z'] for v in pts if t-60<v['at']<=t)
            fence=ma(t//20-1)['fence'] if k=='mixed' else mb(t//20-1-delta)['fence']
            return [round(x,3) for x in (z0,z1,fence)]
        for x in row['eligible']:
            if x['id']==i and x['at']<=choices[-1]['at']:
                a1=ma(x['at']//20-1)
                assert a1['z']==x['z'] and a1['fence']==x['fence']
        result=row['events'][i-1]['candidate']
        out.append(dict(path=str(p),owner=i,onset=e['onset'],mute=e['mute'],lagSamples=shift,
            first=choices[0]['at'],opportunities=[x['at'] for x in choices],result=result,
            mixed=report('mixed'),control=report('control'),points=pts))
        print(p,i,shift,report('mixed'),report('control'),result['status'],result['at'])
assert len(out)==7 and sum(len(r['opportunities']) for r in out)==23
(E/'acoustic-trajectories.json').write_text(json.dumps(out,indent=2))
