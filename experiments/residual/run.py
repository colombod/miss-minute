"""One fixed fit, followed by a separately locked C++ replay. Run from repo root."""
import ctypes as ct
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
from scipy.linalg import solve_toeplitz
import torch

sys.path.insert(0,'experiments/badge-fit')
from alignment import labels, near, read, sha

D=Path('.private/residual')
S=Path('experiments/residual')
P=Path('experiments/paired-intent')
E=Path('contracts/evidence')
W=S/'residual.npz'
TRAIN=range(1,13)
SEED=4117

def record(path,value):
    with path.open('x') as out:
        json.dump(value,out,indent=2,allow_nan=False)
        out.write('\n')

def sources():
    files=[S/'protocol.md',S/'front.cpp',S/'run.py',P/'detector.hpp',P/'features.hpp',
           P/'portable.cpp',Path('firmware/main/spectrum.hpp'),Path('experiments/badge-fit/alignment.py'),
           E/'badge-captures.json']
    return {str(p):sha(p) for p in files}

def build(dest,*units):
    subprocess.run(['clang++','-std=c++17','-Wall','-Wextra','-Werror','-O3','-ffp-contract=off',
                    '-dynamiclib','-I',D,'-I',P,'-I','firmware/main',*units,'-o',dest],check=True)
    lib=ct.CDLL(str(dest))
    lib.extract.argtypes=[ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_void_p]
    lib.extract.restype=None
    return lib

def features(lib,pcm,h,gain=None):
    pcm=np.ascontiguousarray(pcm,dtype='<i2')
    assert pcm.shape==(192000,2) and h.shape==(384,) and h.dtype==np.float32
    if gain is not None:
        assert gain.shape==(32,) and gain.dtype==np.float32
    x=np.zeros((400,96),'f')
    lib.extract(pcm.ctypes.data,400,h.ctypes.data,None if gain is None else gain.ctypes.data,x.ctypes.data)
    assert np.isfinite(x).all()
    return x

def calibrate(lib):
    # Zero-extended correlation, target mic delayed by 8 samples.
    xx=np.zeros(384)
    xy=np.zeros(384)
    for i in TRAIN:
        m,r=read(i,'control').astype(float).T
        M,R=np.fft.rfft([m,r],n=524288)
        xx+=np.fft.irfft(abs(R)**2)[:384]
        xy+=np.fft.irfft(M*R.conj())[np.arange(384)-8]
    xx[0]*=1.0001
    h=solve_toeplitz(xx,xy)[::-1].astype('f')
    levels=np.vstack([features(lib,read(i,'control'),h) for i in TRAIN]).astype(float)
    power=np.mean(levels**2,axis=0)
    gain=np.sqrt(power[:32]/np.maximum(power[32:64],1e-8)).astype('f')
    return h,gain

def target(i,row):
    y=np.zeros(192000)
    weight=np.ones(400,'f')
    for event,k in zip(row['events'],[36000,122400]):
        start=event['start']
        y[start:start+36000]=near(i)[k:k+36000]
        t=np.arange(1,401)*20-event['onset']
        weight[(t>=0)&(t<200)]=4
    rms=np.sqrt(np.mean(y.reshape(-1,480)**2,axis=1))
    active=(rms>.1*np.percentile(rms,90)).astype('f')
    return active,np.where(active,weight,1.)

def network():
    return torch.nn.GRU(96,48,batch_first=True),torch.nn.Linear(48,1)

def fit():
    assert not W.exists()
    lib=build(D/'front.dylib',S/'front.cpp')
    rows=[labels(i) for i in TRAIN]
    assert all(r['valid'] for r in rows)
    record(D/'fit.lock',sources())
    h,g=calibrate(lib)
    examples=[]
    for row in rows:
        i=row['id']
        examples.append((features(lib,read(i,'control'),h,g),np.zeros(400,'f'),np.ones(400,'f')))
        examples.append((features(lib,read(i,'mixed'),h,g),*target(i,row)))
    x,y,w=[torch.from_numpy(np.stack(a)) for a in zip(*examples)]
    torch.manual_seed(SEED)
    torch.use_deterministic_algorithms(True)
    gru,head=network()
    params=[*gru.parameters(),*head.parameters()]
    opt=torch.optim.AdamW(params,lr=.003)
    for epoch in range(128):
        opt.zero_grad(set_to_none=True)
        loss=torch.nn.functional.binary_cross_entropy_with_logits(head(gru(x)[0]).squeeze(-1),y,weight=w)
        assert torch.isfinite(loss)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(params,1.)
        opt.step()
    with W.open('xb') as f:
        np.savez(f,coeff=h,floor_gain=g,**{k:v.detach().numpy() for obj in (gru,head) for k,v in obj.named_parameters()})
    result=dict(model=sha(W),sources=sources(),training=list(TRAIN),seed=SEED,epochs=128,
                finalLoss=loss.item(),frames=y.numel(),onsetFrames=int((w>1).sum()),torch=torch.__version__)
    assert result['sources']==json.loads((D/'fit.lock').read_text())
    record(E/'residual-fit.json',result)
    print('sealed',result['model'],result['frames'],result['finalLoss'])

def infer(lib,x):
    p=np.zeros(400,'f')
    e=np.zeros(400,'u1')
    lib.scores(x.ctypes.data,400,p.ctypes.data,e.ctypes.data)
    assert np.isfinite(p).all()
    return p,((np.flatnonzero(e)+1)*20).tolist()

def freeze():
    meta=json.loads((E/'residual-fit.json').read_text())
    assert meta['model']==sha(W) and meta['sources']==sources()
    with np.load(W,allow_pickle=False) as data,(D/'weights.hpp').open('w') as f:
        print('#pragma once\nnamespace weights {',file=f)
        for k,v in data.items():
            assert k.isidentifier() and np.isfinite(v).all()
            print('inline constexpr float '+k+'[]={',file=f)
            for line in np.array_split(v.ravel(),max(1,v.size//8)):
                print(','.join(f'{a:.9e}f' for a in line)+',',file=f)
            print('};',file=f)
        print('}',file=f)
        gru,head=network()
        for obj in (gru,head):
            obj.load_state_dict({k:torch.from_numpy(data[k]) for k in obj.state_dict()})
        h,g=data['coeff'],data['floor_gain']
    lib=build(D/'sealed.dylib',S/'front.cpp',P/'portable.cpp')
    lib.scores.argtypes=[ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_void_p]
    lib.scores.restype=None
    rng=np.random.default_rng(4118)
    pcm=rng.integers(-500,501,(192000,2),dtype=np.int16)
    x=features(lib,pcm,h,g)
    pcm[96000:]=0
    assert np.array_equal(x[:200],features(lib,pcm,h,g)[:200])
    # Artificial echo of known delay must cancel across frame boundaries.
    pcm[:,0]=np.roll(pcm[:,1],4)
    impulse=np.zeros(384,'f')
    impulse[-13]=1
    assert not features(lib,pcm,impulse)[:,:32].any()
    error=0.
    for _ in range(16):
        z=rng.standard_normal((400,96)).astype('f')
        with torch.no_grad():
            ref=torch.sigmoid(head(gru(torch.from_numpy(z))[0])).numpy().ravel()
        p,events=infer(lib,z)
        error=max(error,float(abs(ref-p).max()))
        expected=[]
        run=until=0
        for t,v in enumerate(ref,1):
            run=run+1 if v>=.85 else 0
            if run>=3:
                if t>until:expected.append(20*t)
                until=t+55
        assert events==expected
    assert error<1e-4
    return lib,h,g,dict(model=sha(W),library=sha(D/'sealed.dylib'),parity=error,frames=6400)

def validate():
    lib,h,g,seal=freeze()
    report=dict(seal=seal,rows=[],passed=False)
    record(D/'validation.lock',seal)
    for i in range(13,25):
        row=labels(i)
        for lane in ['control','mixed']:
            _,events=infer(lib,features(lib,read(i,lane),h,g))
            row[lane]['decisions']=events
        events=row['mixed']['decisions']
        starts=[e['onset'] for e in row['events']]
        delays=[next((t-s for t in events if s<=t<s+2000),None) for s in starts]
        extra=[t for t in events if not any(s<=t<s+2000 for s in starts)]
        ok=row['valid'] and not row['control']['decisions'] and len(events)==2 and all(d is not None and d<300 for d in delays)
        row.update(strict=ok,delays=delays,extra=extra)
        report['rows'].append(row)
        print(i,row['valid'],ok,delays,row['control']['decisions'],events,flush=True)
    report['passed']=all(r['strict'] for r in report['rows'])
    record(E/'residual-validation.json',report)
    print('gate',report['passed'],seal)

if __name__=='__main__':
    D.mkdir(exist_ok=True)
    torch.set_num_threads(3)
    {'fit':fit,'validate':validate}[sys.argv[1]]()
