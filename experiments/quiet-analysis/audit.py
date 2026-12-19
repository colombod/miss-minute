"""Prespecified diagnostic contrasts only. No detector selection or calibration."""
from pathlib import Path
import ctypes as ct,json,hashlib
import numpy as np
from scipy.signal import fftconvolve
D=Path('.private')
E=Path('contracts/evidence')
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
archive=load(E/'temporal-echo.json')
quiet=load(E/'temporal-quiet.json')
for doc in (archive,quiet):
    for p,h in doc['seal'].items():assert sha(p)==h,p
fir=np.load('experiments/residual/residual.npz')['coeff'][::-1].astype(float)
lib=D/'quiet-analysis/trace.dylib'
fn=ct.CDLL(str(lib)).trace
fn.argtypes=[ct.c_void_p]*3+[ct.c_int,ct.c_int,ct.c_void_p]
fn.restype=None
def trace(data,splice=-1,state=None):
    n=len(data)//480
    assert np.abs(data).max()<32768
    pcm=np.ascontiguousarray(data,dtype='<i2')
    scores=np.zeros(n,'f');states=np.zeros((n,48),'f')
    fn(pcm.ctypes.data,scores.ctypes.data,states.ctypes.data,n,splice,None if state is None else state.ctypes.data)
    return scores,states
def rms(x):return float(np.sqrt(np.mean(x*x)))
def residual(x):return x[:,0]-fftconvolve(x[:,1],fir)[8:192008]
def summary(scores,at):
    j=at//480
    s=scores[j:j+15]
    triples=np.minimum.reduce([s[2:],s[1:-1],s[:-2]])
    ix=np.flatnonzero(triples>=.85)
    return dict(firstMs=round((j+3+int(ix[0]))*20-at/24,2) if len(ix) else None,
                peak=float(s.max()),bestTriple=float(triples.max()),frames=s.tolist())
def read(folder,i,lane,digest):
    p=D/folder/str(i)/(lane+'.pcm')
    assert sha(p)==digest
    return np.fromfile(p,'<i2').reshape(-1,2).astype(float)
def record(i,n,fresh):
    if fresh:
        r=next(r for r in quiet['rows'] if r['id']==i)
        event=r['events'][n]
        at=event['sample']; lag=event['mixLag'];clag=event['ctrlLag']
        folder='temporal-quiet';lanes=r['lanes']
    else:
        folder='badge-fit' if i==20 else 'drive-recapture'
        lanes=next(r for r in archive['rows'] if r['source']==folder and r['id']==i)
        at=round(lanes['onsets'][n]*24)
        lag=lanes['mixed']['lags'][n];clag=lanes['control']['lags'][n]
    for name in ['ref.pcm','near.wav']:
        assert sha(D/folder/str(i)/name)==sha(D/'temporal-quiet'/str(i)/name)
    m,c=[read(folder,i,k,lanes[k]['sha']) for k in ['mixed','control']]
    c=np.roll(c,lag-clag,axis=0)
    # Both problem windows end before any actual mute in that response.
    s=slice(at,at+7200)
    diff=m[s,0]-c[s,0]
    bg=residual(c)[s];error=residual(m)[s]
    scores,states=trace(m)
    stats=dict(atMs=at/24,lag=lag,score=summary(scores,at),
               refMismatch=rms(m[s,1]-c[s,1]),ref=rms(c[s,1]),echo=rms(c[s,0]),
               background=rms(bg),speechEstimate=rms(diff),residual=rms(error),
               speech60=[rms(x) for x in diff.reshape(5,-1)],
               echo60=[rms(x) for x in c[s,0].reshape(5,-1)],
               speechToEchoDb=20*np.log10(rms(diff)/rms(c[s,0])),
               residualToBackgroundDb=20*np.log10(rms(error)/rms(bg)))
    return stats,m,c,at,states
rows=[]
for i,n in [(20,0),(21,1)]:
    past=record(i,n,False);now=record(i,n,True)
    p,m,c,a,states=now
    b=past[3]
    assert p['score']['firstMs']==(298.46 if i==20 else None)
    # Replace only the hidden vector at the start of the frame containing onset.
    swapped=summary(trace(m,a//480,past[4][b//480])[0],a)
    # Reconstruct the same control plus the same near estimate, changing only
    # playback position relative to speech. Preserve frame phase and gain.
    matrix={}
    for name,(_,mix,ctrl,t,_) in [('earlier',past),('quiet',now)]:
        near=mix[:,0]-ctrl[:,0]
        for position,(_,_,_,u,_) in [('earlier',past),('quiet',now)]:
            x=c.copy()
            lo=u-2400;hi=u+7200
            x[lo:hi,0]+=near[t-2400:t+7200]
            matrix[name+'At'+position]=summary(trace(x)[0],u)
    rows.append(dict(pair=i,event=n+1,earlier=past[0],quiet=p,previousStateOnly=swapped,cross=matrix))
fit=[r['onsets'][n]-3600*n for r in archive['rows'] if r['group']=='fit' for n in range(2)]
result=dict(rows=rows,fitPhaseMs=[min(fit),max(fit)],hashes={str(p):sha(p) for p in [lib,__file__,'experiments/quiet-analysis/trace.cpp',E/'temporal-quiet.json',E/'temporal-echo.json']})
with (E/'quiet-analysis.json').open('x') as out:json.dump(result,out,indent=2,allow_nan=False)
