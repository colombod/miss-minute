"""Trailing harmonic evidence. Windows are three consecutive 20 ms frames."""
import numpy as np
from pathlib import Path
src=Path('.private/flow-control/shadow/main/paired-intent/weights.hpp')
coef=src.read_text().split('coeff[]={')[1].split('}')[0]
h=np.fromstring(coef.replace('f','').strip().strip(','),sep=',').astype('f').astype(float)
assert len(h)==384

def autocorr(samples):
    # Correlation of the overlapping vectors, with a window-wide DC removal.
    result=[]
    for i in range(0,len(samples),128):
        x=samples[i:i+128]
        x=x-x.mean(axis=1,keepdims=True)
        s=np.cumsum(x*x,axis=1)
        spectrum=np.fft.rfft(x,2048)
        cross=np.fft.irfft(spectrum*spectrum.conj(),2048)[:,55:301]
        ends=np.arange(55,301)
        d=np.sqrt(s[:,1439-ends]*np.maximum(0,s[:,-1:]-s[:,ends-1]))
        result.append(np.divide(cross,d,where=d>0,out=np.zeros_like(d)))
    return np.vstack(result)

def windows(x):
    return np.lib.stride_tricks.sliding_window_view(x,1440)[::480]

def evidence(pcm):
    mic,ref=pcm.reshape(-1,2).astype(float).T
    delayed=np.r_[np.zeros(8),mic[:-8]]
    residual=delayed-np.convolve(ref,h[::-1])[:len(ref)]
    def powers(x):
        return np.lib.stride_tricks.sliding_window_view(np.sum(x.reshape(-1,480)**2,axis=1),3)
    r,m=powers(residual),powers(delayed)
    strong=(4*r<m).sum(axis=1)
    moderate=(2*r<m).sum(axis=1)
    total=r.sum(axis=1)
    share=np.divide(r.max(axis=1),total,out=np.zeros_like(total),where=total>0)
    a,b=autocorr(windows(residual)),autocorr(windows(ref))
    i=a.argmax(axis=1);j=np.arange(len(i))
    av,bv=a[j,i],b[j,i]
    impulse=(total>0)&(10*r.max(axis=1)>=9*total)
    flags=(strong>=2)+2*(moderate>=2)+4*(av>.5)+8*(bv>.5)+16*impulse
    flags=np.r_[0,0,flags].astype('u1')
    data=[None,None]
    for k in j:
        shared=bool(av[k]>.5 and bv[k]>.5)
        tag='tracking' if strong[k]>=2 else 'harmonic' if moderate[k]>=2 and shared else 'transient' if impulse[k] and av[k]<=.5 else 'unresolved'
        data.append(dict(tag=tag,strong=int(strong[k]),moderate=int(moderate[k]),
            lag=int(i[k])+55,residual=float(av[k]),reference=float(bv[k]),
            concentration=float(share[k]),shared=shared))
    return flags,data
