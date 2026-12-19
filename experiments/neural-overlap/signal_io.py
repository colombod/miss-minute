from pathlib import Path
import numpy as np
from scipy.signal import firwin,lfilter
import wave,hashlib,json

D=Path('.private/neural-overlap')
R=D/'recordings'
S=16000
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(path):
    with wave.open(str(path),'rb') as f:
        assert f.getnchannels()==1 and f.getsampwidth()==2
        rate=f.getframerate()
        x=np.frombuffer(f.readframes(f.getnframes()),'<i2').astype(np.float32)/32768
    if rate==16000:return x
    assert rate==48000
    # Identical causal anti-alias filters. Group delay 24 input samples.
    return lfilter(firwin(49,.30),[1.],x)[::3].astype(np.float32)
def pair(idx,kind):
    m,r=[load(R/f'{idx}-{kind}-{suffix}.wav') for suffix in ('mic','lpb')]
    n=min(len(m),len(r))
    return m[:n],r[:n]
def levels(x,n=160):
    return np.sqrt(np.mean(x[:len(x)//n*n].reshape(-1,n).astype(float)**2,axis=1))
def p90(x):
    v=x[x>0]
    if not len(v):raise ValueError('silent')
    return float(np.percentile(v,90))
def anchor(x):
    e=levels(x)
    high=e>p90(e)*.1
    i=next(i for i in range(len(high)-5) if high[i] and high[i:i+5].sum()>=3)
    return i*160
def sites(m,r):
    out=[]
    a,b=levels(m),levels(r)
    ma,mb=p90(a),p90(b)
    def score(i):
        u,v=(np.sqrt(np.mean((x[i-6:i+30].reshape(6,6)/p)**2,axis=1)) for x,p in [(a,ma),(b,mb)])
        return float(min(min(u),min(v)))
    for lo,hi in [(200,len(a)//2-220),(len(a)//2+100,len(a)-220)]:
        best,i=max((score(i),-i) for i in range(lo,hi,2))
        if best<=.1:raise ValueError('insufficient overlap')
        out.append(dict(sample=-i*160,minRelativeRms=best))
    return out
def mix(m,near,points,db):
    n=near[:S*2].copy()
    assert len(n)==2*S
    n[-160:]*=np.linspace(1,0,160)
    y=m.copy()
    for item in points:
        i=item['sample']
        x=m[i:i+4800]
        g=np.linalg.norm(x)/np.linalg.norm(n[:4800])*10**(db/20)
        y[i:i+len(n)]+=g*n
    return y
def inspect():
    mapping=json.loads((D/'recordings.json').read_text())
    assert len(mapping)==143
    result=[]
    for i in range(32):
        m,r=pair(i,'far')
        double,play=pair(i,'double')
        rec=dict(id=i,duration=len(double)/S,controlLength=len(m)/S,
                 files={nm:sha(R/nm) for nm,_ in mapping if nm.startswith(str(i)+'-')})
        if (R/f'{i}-near-mic.wav').exists():
            near=load(R/f'{i}-near-mic.wav')
            k=anchor(near)
            rec['anchor']=k
            try:
                points=sites(m,r)
                y=mix(m,near[k:],points,0)
                z=mix(m,near[k:],points,-10)
                # Same fixed attenuation on a pair if any input would clip,
                # never normalize the detector output or individual trials.
                peak=max(abs(m).max(),abs(y).max(),abs(z).max(),abs(r).max())
                rec.update(sites=points,pairScale=1./max(1.,float(peak)*1.01))
            except ValueError as exc:rec['invalid']=str(exc)
        result.append(rec)
    return result
if __name__=='__main__':
    items=inspect()
    print('ID count',len(items),'human clips',sum('anchor' in x for x in items),'invalid',[x['id'] for x in items if 'invalid' in x])
    print('samples / onset',[x['anchor']//16 for x in items if 'anchor' in x])
    print('seconds',[round(x['duration'],1) for x in items])
    (D/'manifest.json').write_text(json.dumps(items,indent=2))
