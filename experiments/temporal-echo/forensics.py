"""Read-only postmortem. No hardware, transcription, or detector changes."""
import sys,json,ctypes as ct,hashlib
from pathlib import Path
import numpy as np
from scipy.signal import fftconvolve,resample_poly
sys.path.insert(0,'experiments/neural-overlap')
import stream
D=Path('.private/temporal-echo')
E=Path('contracts/evidence')
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
original=load(E/'temporal-echo.json')
actual=load(E/'temporal-device.json')
for doc in (original,actual):
    for p,digest in doc['seal'].items():assert sha(p)==digest,p
fn=ct.CDLL(str(D/'compare.dylib')).compare
fn.argtypes=[ct.c_void_p]*6;fn.restype=None
h=np.load('experiments/residual/residual.npz')['coeff'][::-1].astype(float)
model=stream.factory()
def rms(x):return round(float(np.mean(x*x)**.5),2)
def inspect(folder,i,lane,digest,cuts):
    file=Path('.private')/folder/str(i)/(lane+'.pcm')
    assert sha(file)==digest
    data=np.fromfile(file,'<i2')
    m,r=data.reshape(-1,2).astype(float).T
    pred=fftconvolve(r,h)[8:192008]
    res=m-pred
    voice=stream.Speech(model)
    scores=[voice.push(frame) for frame in resample_poly(res/32768,2,3).astype('f').reshape(-1,512)]
    def window(lo,hi):
        k=slice(lo*24,hi*24)
        return dict(mic=rms(m[k]),ref=rms(r[k]),pred=rms(pred[k]),res=rms(res[k]),
                    speechMs=sum(32 for t in voice.active if lo+32<=t<=hi))
    out=dict(sha=digest,lead=window(0,200),beforeSecond=window(3600,3800),
             spans=[window(1000,3500),window(4400,7300)])
    if cuts:
        # TX ids are not logged per frame. Use nominal response intervals.
        ids=np.zeros(400,'u8');ids[10:190]=1;ids[190:370]=2
        old=np.zeros(400,'u1');new=old.copy()
        v=np.zeros((400,8),'u4');raw=np.zeros((400,5),'f8')
        fn(*(x.ctypes.data for x in [data,ids,old,new,v,raw]))
        out.update(baseline=((np.flatnonzero(old==1)+1)*20).tolist(),
                   replay=((np.flatnonzero(new==1)+1)*20).tolist(),events=[])
        for ms in cuts:
            t=ms//20-1
            q=window(ms-60,ms)
            q.update(ms=ms,run=int(raw[t,4]),sim=round(float(v[t,0])/65536,4),
                     history=int(v[t,5]),route=int(v[t,7]),
                     vadPeak=round(max(scores[(ms-60)//32:(ms+160)//32]),4))
            out['events'].append(q)
    return out
rows=[]
for row in actual['rows']:
    i=row['id']
    prior=next(a for a in original['rows'] if a['group']=='duplex' and a['id']==i)
    for lane,meta in row['lanes'].items():
        cuts=[x*10 for x in meta['metrics']['FDCUTS'][1:]]
        a=inspect(D.name,i,lane,meta['sha'],cuts)
        b=inspect(prior['source'],i,lane,prior[lane]['sha'],None)
        rows.append(dict(id=i,lane=lane,current=a,prior=b))
        print(i,lane,a['baseline'],a['replay'],a['events'])
        print('lead mic and intersegment mic',[(x['lead']['mic'],x['beforeSecond']['mic']) for x in (a,b)],a['spans'])
with (E/'temporal-forensics.json').open('x') as out:
    json.dump(dict(vad=sha(stream.SILERO),script=sha(__file__),rows=rows),out,indent=2)
