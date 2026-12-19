"""One independent C++ attribution test. No fitting or model selection."""
import ctypes as ct
from pathlib import Path
import numpy as np
from scipy.signal import correlate,resample_poly
import json,sys,datetime
sys.path.insert(0,'experiments/neural-overlap')
from signal_io import sha,load,S,sites,anchor,p90,levels
from corpus import plan
P=Path('.private/paired-intent')
T=P/'test'
SRC=Path(__file__).parent
E=Path('contracts/evidence')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def cfg():
    lib=ct.CDLL(str(P/'portable.dylib'))
    fn=lib.scores
    fn.argtypes=[ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_void_p]
    fn.restype=None
    feature=ct.CDLL(str(P/'features.dylib')).extract
    feature.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_void_p]
    feature.restype=None
    return fn,feature

def outputs(api,m,r):
    fn,feature=api
    assert len(m)==len(r) and m.dtype==r.dtype==np.dtype('<i2')
    m,r=np.ascontiguousarray(m),np.ascontiguousarray(r)
    n=len(m)//480
    values=np.empty((n,96),'f')
    feature(m.ctypes.data,r.ctypes.data,n,values.ctypes.data)
    probs=np.empty(n,'f')
    starts=np.empty(n,'u1')
    fn(values.ctypes.data,n,probs.ctypes.data,starts.ctypes.data)
    assert np.isfinite(probs).all()
    return ((np.flatnonzero(starts)+1)*20).tolist()
def adc(*tracks):
    data=resample_poly(np.stack(tracks),3,2,axis=1)
    g=.99/max(1.,float(abs(data).max()))
    return g,np.rint(data*(g*32768)).astype('<i2')
def pair(i,lane):
    m,r=[load(T/f'{i}-{lane}-{k}.wav') for k in ['mic','lpb']]
    n=min(len(m),len(r))//320*320
    return m[:n].astype(float),r[:n].astype(float)
def calibrate(m,r):
    k=4*S
    a=m[:k]
    b=r[:k-S//2]
    b=b-b.mean()
    c=np.abs(correlate(a,b,mode='valid'))
    lag=int(np.argmax(c))
    z=a[lag:lag+len(b)]
    corr=c[lag]/max(1.e-10,np.linalg.norm(z-z.mean())*np.linalg.norm(b))
    return m[k:],r[k-lag:len(r)-lag],dict(ms=lag/16,peak=float(corr))
def excerpts(i):
    near=load(T/f'{i}-near-mic.wav')
    result=[]
    for half in np.array_split(near,2):
        k=anchor(half)
        v=np.zeros(2*S)
        x=half[k:k+len(v)]
        v[:len(x)]=x
        if not np.any(v[:4800]):raise ValueError('silent')
        v[-160:]*=np.linspace(1,0,160)
        result.append(v)
    return result
def room(i,r):
    def delayed(ms):
        n=ms*16
        return np.pad(r[:-n],(n,0))
    y=.8*delayed(5)+.3*delayed(17)-.15*delayed(48)
    if i%3:
        t=np.arange(len(y))/S
        y+=.35*delayed(73)+.002*np.sin(2*np.pi*87*t)
    if i%3==2:
        t=np.arange(6400)/S
        y[5*S:5*S+len(t)]+=.15*np.exp(-23*t)*np.cos(2*np.pi*697*t)
    return y
def score(events,control,starts):
    delays=[next((t-s for t in events if s<=t<s+2000),None) for s in starts]
    extra=[t for t in events if not any(s<=t<s+2000 for s in starts)]
    return dict(delays=delays,extra=extra,strict=not extra and not control and len(events)==2
                and all(d is not None and d<300 for d in delays))
def test(api,i,m,r):
    y=m.copy()
    result=dict(seconds=len(r)/S)
    try:
        clips=excerpts(i)
        points=sites(m,r)
        for p,clip in zip(points,clips):
            j=p['sample']
            g=np.linalg.norm(m[j:j+4800])/np.linalg.norm(clip[:4800])
            y[j:j+len(clip)]+=g*clip
    except (ValueError,StopIteration) as error:
        g,(a,b)=adc(m,r)
        return dict(**result,gain=g,invalid=str(error) or 'no onset',control=outputs(api,a,b),strict=False)
    gain,(a,b,c)=adc(m,r,y)
    control=outputs(api,a,b)
    events=outputs(api,c,b)
    starts=[p['sample']//16 for p in points]
    return dict(**result,gain=gain,starts=starts,overlap=[p['minRelativeRms'] for p in points],
                control=control,events=events,**score(events,control,starts))
def native(api,i):
    m,r,lag=calibrate(*pair(i,'native'))
    gain,(a,b)=adc(m,r)
    times=outputs(api,a,b)
    power=levels(r,320)
    active=power>.1*p90(power)
    # First four seconds were removed from the original recording.
    valid=[k for k in range(3,len(active)+1) if (k-3+200)*3>=2*(len(active)+200)
           and active[k-3:k].all()]
    return dict(calibration=lag,gain=gain,seconds=len(r)/S,events=times,
                eligibleMs=len(valid)*20,final=[t for t in times if t//20 in valid])
def regressions(api):
    from qualify import legacy
    results={}
    for name,y,r,extra in legacy():
        if not extra:
            g,(a,b)=adc(y,r)
            results[name]=dict(gain=g,events=outputs(api,a,b))
        else:
            raw,starts=extra
            g,(a,b,c)=adc(y,r,raw)
            events=outputs(api,a,b)
            control=outputs(api,c,b)
            results[name]=dict(gain=g,control=control,events=events,**score(events,control,starts))
    return results
def preflight():
    manifest=json.loads((T/'mapping.json').read_text())
    assert manifest==plan()
    for i in range(92):
        m,r,lag=calibrate(*pair(i,'native'))
        assert len(m)==len(r)>16000 and p90(levels(r))>0
        if i<90:
            m,r=pair(i,'far')
            assert len(r)>10*S
            assert np.isfinite(load(T/f'{i}-near-mic.wav')).all()
    return {f:sha(T/f) for f in manifest}
def main():
    report=E/'paired-score.json'
    if report.exists() or (P/'once.jsonl').exists():raise RuntimeError('sealed')
    hashes=preflight()
    api=cfg()
    files=[*sorted(SRC.glob('*.hpp')),*sorted(SRC.glob('*.cpp')),SRC/'score.py',SRC/'contract.md',
           SRC/'score-plan.md',SRC/'corpus.py',P/'features.dylib',P/'portable.dylib',P/'target/detector.o',
           SRC/'adc-gru.npz',E/'paired-fit.json',T/'mapping.json',Path('experiments/neural-overlap/qualify.py'),
           Path('experiments/neural-overlap/signal_io.py')]
    fit=json.loads((E/'paired-fit.json').read_text())
    assert sha(SRC/'adc-gru.npz')==fit['sha']
    for k,h in fit['hashes'].items():assert sha(k)==h
    rows=[]
    result=dict(files=hashes,hashes={str(f):sha(f) for f in files},start=now(),
                parity=json.loads((P/'parity.json').read_text()),rows=rows)
    with (P/'once.jsonl').open('x') as out:
        print(json.dumps(result),file=out,flush=True)
        for i in range(92):
            row=dict(id=i,native=native(api,i))
            if i<90:
                m,r=pair(i,'far')
                row['simulated']=test(api,i,room(i,r),r)
                a,b,lag=calibrate(m,r)
                row['physical']=dict(calibration=lag,**test(api,i,a,b))
            rows.append(row)
            print(json.dumps(row),file=out,flush=True)
            print(i,flush=True)
        result['regressions']=regressions(api)
    result['end']=now()
    with report.open('x') as out:json.dump(result,out,indent=2);out.write('\n')
if __name__=='__main__':main()
