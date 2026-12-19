"""Validity checks for speech-over-playback trials. The observer never sees labels."""
import numpy as np

def frames(x):
    a=np.asarray(x,dtype=float)
    if a.ndim!=1 or len(a)%480 or not len(a) or not np.isfinite(a).all():
        raise ValueError('expected complete finite 20 ms frames')
    if np.max(abs(a))>=32767:raise ValueError('clipped recording')
    return np.sqrt((a.reshape(-1,480)**2).mean(axis=1))

def level(f):
    positive=f[f>0]
    if not len(positive):raise ValueError('no playback')
    return max(20.,float(np.percentile(positive,90))*.1)

def measure(f,i):
    if i<3 or i+15>len(f):raise ValueError('missing overlap context')
    return np.sqrt((f[i-3:i+15].reshape(6,3)**2).mean(axis=1))

def check(ref,ms):
    if ms%20:raise ValueError('unaligned onset')
    f=frames(ref)
    rms=measure(f,ms//20)
    if min(rms)<=level(f):raise ValueError('insufficient playback during interruption')
    return rms

def select(ref):
    f=frames(ref)
    starts=[]
    for lo,hi in [(100,175),(300,375)]:
        _,idx=max((min(measure(f,i)),-i) for i in range(lo,hi))
        ms=-idx*20
        check(ref,ms)
        starts.append(ms)
    return starts

def twins(control,test,ref,starts,words):
    if not (control.shape==test.shape==ref.shape):raise ValueError('unpaired length')
    if not len(words) or len(words)!=len(starts):raise ValueError('unpaired injection')
    frames(control);frames(test)
    expected=control.astype(float).copy()
    end=0
    for ms,speech in zip(starts,words):
        check(ref,ms)
        at=ms*24
        if at<end or at+len(speech)>len(ref):raise ValueError('overlap between injections or missing tail')
        if not np.any(speech[:7200]):raise ValueError('silent near voice')
        expected[at:at+len(speech)]+=speech
        end=at+len(speech)
    if not np.array_equal(expected,test):raise ValueError('changed background or injection')
