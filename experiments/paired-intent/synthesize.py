"""Independent, deterministic training mixtures. No qualification assets."""
import ctypes as ct
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from scipy.signal import fftconvolve,resample_poly,lfilter
P=Path('.private/paired-intent')
N=72000
T=150
COUNT=24576
F=96
X=P/'examples.f16'
def init():
    global bank,extract,rows
    bank=np.load(P/'words.npy',mmap_mode='r')
    dll=ct.CDLL(str(P/'features.dylib'))
    extract=dll.extract
    extract.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_void_p]
    extract.restype=None
    rows=np.memmap(X,mode='r+',dtype=np.float16,shape=(COUNT,T,F+1))
def word(rng):
    a=bank[rng.integers(len(bank))]
    return a*rng.choice([-1.,1.])
def rms(x):return np.sqrt(np.mean(x*x)+1.e-10)
def db(rng,low,high):return 10**(rng.uniform(low,high)/20)
def room(rng,x):
    # ADC-synchronous near-field direct path, early reflections and decay.
    delay=rng.integers(1,145)
    h=np.zeros(3600)
    h[delay]=1
    k=rng.integers(delay+1,delay+920,10)
    h[k]=rng.uniform(-.45,.45,len(k))*np.exp(-(k-delay)/600.)
    h[delay+1:]+=rng.normal(0,.018,len(h)-delay-1)*np.exp(-np.arange(len(h)-delay-1)/rng.uniform(200,1500))
    if rng.random()<.75:h=lfilter([1,-rng.uniform(.2,.96)],[1,-rng.uniform(-.4,.7)],h)
    return fftconvolve(x,h,mode='full')[:N]
def sample(i):
    rng=np.random.default_rng(4117+i)
    ref=np.concatenate([word(rng) for _ in range(3)])
    ref=ref*db(rng,40,74)
    if rng.random()<.4:
        k=rng.integers(N//3,N*2//3)
        ref[k:]*=db(rng,-12,8)
    if rng.random()<.08:ref.fill(0)
    ref=ref.clip(-32768,32767)
    drive=db(rng,59,96)
    source=drive*np.tanh(ref/drive)
    echo=room(rng,source)
    if rng.random()<.18:
        k=rng.integers(N//4,N*3//4)
        echo[k:]=room(rng,source)[k:]
    echo*=db(rng,-26,5)
    background=lfilter([1],[1,-rng.uniform(.1,.98)],rng.standard_normal(N))
    background*=db(rng,1,39)/rms(background)
    t=np.arange(N)/24000.
    if rng.random()<.55:
        f=rng.uniform(45.,470.)
        background+=db(rng,6,43)*(np.sin(t*6.283*f)+.4*np.sin(t*6.283*f*2))
    if rng.random()<.62:
        for _ in range(rng.integers(1,5)):
            k=rng.integers(0,N-9600)
            decay=np.exp(-np.arange(9600)/rng.uniform(30,3000))
            pitch=rng.uniform(70.,4400.)
            burst=np.cos(6.283*t[:9600]*pitch)+rng.uniform(0,1.3)*rng.standard_normal(9600)
            background[k:k+9600]+=burst*decay*db(rng,42,81)
    near=np.zeros(N)
    if rng.random()<.78:
        for j in range(2):
            k=rng.integers(0,12000)+j*36000
            near[k:k+24000]=word(rng)*db(rng,42,68)
        near=room(rng,near)
    mic=echo+background+near
    mic=np.clip(np.rint(mic),-32768,32767).astype('<i2')
    ref=np.rint(ref).astype('<i2')
    out=np.empty((T,F),np.float32)
    extract(mic.ctypes.data,ref.ctypes.data,T,out.ctypes.data)
    levels=lambda x:np.sqrt(np.mean(x.reshape(T,480)**2,axis=1))
    # Label only active human speech above the local ambient floor.
    active=levels(near)>np.maximum(25.,levels(background))
    rows[i,:,:F]=out
    rows[i,:,F]=active
    return int(active.sum())
def main():
    audio=np.load(P/'train.npy')
    words=np.lib.format.open_memmap(P/'words.npy',mode='w+',dtype='f',shape=(8192,24000))
    for i in range(0,len(words),64):
        x=resample_poly(audio[i:i+64].astype('f'),3,2,axis=1)
        words[i:i+64]=x/np.sqrt((x*x).mean(axis=1,keepdims=True)+1e-10)
    words.flush()
    with X.open('xb') as f:f.truncate(COUNT*T*(F+1)*2)
    total=0
    with ProcessPoolExecutor(4,initializer=init) as p:
        for i,k in enumerate(p.map(sample,range(COUNT),chunksize=16)):
            total+=k
            if (i+1)%1024==0:print(i+1,flush=True)
    (P/'examples.ready').write_text(str(total))
    print('positive',total,'of',COUNT*T,flush=True)
if __name__=='__main__':main()
