"""Measure at logged ticks independently of guessed playback IDs."""
import json,sys,ctypes as ct,hashlib
from pathlib import Path
import numpy as np
from scipy.signal import fftconvolve,resample_poly
sys.path.insert(0,'experiments/neural-overlap')
import stream
D=Path('.private/temporal-echo')
E=Path('contracts/evidence')
rows=json.loads((E/'temporal-forensics.json').read_text())['rows']
fn=ct.CDLL(str(D/'compare.dylib')).compare
fn.argtypes=[ct.c_void_p]*6;fn.restype=None
h=np.load('experiments/residual/residual.npz')['coeff'][::-1].astype(float)
model=stream.factory()
def rms(x):return round(float(np.mean(x*x)**.5),2)
results=[]
for row in rows:
    i,lane=row['id'],row['lane']
    out=[]
    for group in ('current','prior'):
        folder=D if group=='current' else Path('.private/duplex-frozen')
        pcm=np.fromfile(folder/str(i)/(lane+'.pcm'),'<i2')
        assert hashlib.sha256(pcm.tobytes()).hexdigest()==row[group]['sha']
        ids=np.zeros(400,'u8')
        old=np.zeros(400,'u1');new=old.copy()
        v=np.zeros((400,8),'u4');raw=np.zeros((400,5),'f8')
        fn(*(x.ctypes.data for x in [pcm,ids,old,new,v,raw]))
        m,r=pcm.reshape(-1,2).astype(float).T
        res=m-fftconvolve(r,h)[8:192008]
        voice=stream.Speech(model)
        scores=[voice.push(frame) for frame in resample_poly(res/32768,2,3).astype('f').reshape(-1,512)]
        events=[]
        for e in row['current']['events']:
            ms=e['ms'];t=ms//20
            a,b,_,dot,_=raw[t-3:t].sum(axis=0)
            k=slice((ms-60)*24,ms*24)
            events.append(dict(ms=ms,similarity=round(float(dot**2/(a*b)),4) if a*b else 0,
                        run=int(raw[t-1,4]),residual=rms(res[k]),
                        vadAtOrBefore=round(scores[ms//32-1],3),
                        vadFollowing160=round(max(scores[ms//32:(ms+160)//32]),3)))
        out.append(events)
    results.append(dict(id=i,lane=lane,current=out[0],prior=out[1]))
    print(i,lane,out[0],out[1])
with (E/'temporal-windows.json').open('x') as out:
    json.dump(results,out,indent=2)
