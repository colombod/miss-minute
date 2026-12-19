"""Reconstruct local observations. No device, media output or hosted inference."""
from pathlib import Path
import ast, json, hashlib
import numpy as np

root=Path('.private')
lab=root/'eve-audio'
src=Path('scripts/duplex_lab.py')
# Use the original mixer without importing its USB and service dependencies.
tree=ast.parse(src.read_text())
tree.body=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in ('read','stimulus')]
exec(compile(tree,str(src),'exec'))

def estimate(mic,ref):
    # 64 ms reference history, fit only on the prefix. Reweight once to
    # reduce the influence of isolated transients on the path estimate.
    n=1536
    end=36000
    if not ref[:end].any():
        return np.zeros_like(mic)
    X=np.lib.stride_tricks.sliding_window_view(np.pad(ref[:end],(n-1,0)),n)
    weights=np.ones(end)
    for step in range(2):
        gram=np.zeros((n,n))
        rhs=np.zeros(n)
        for i in range(0,end,3000):
            w=weights[i:i+3000]
            a=X[i:i+3000]*w[:,None]
            gram+=a.T@a
            rhs+=a.T@(mic[i:i+3000]*w)
        h=np.linalg.solve(gram+np.eye(n)*np.trace(gram)/n*1e-5,rhs)[::-1]
        if step==0:
            err=abs(mic[:end]-np.convolve(ref[:end],h)[:end])
            weights=np.sqrt(np.minimum(1,3*np.median(err)/np.maximum(err,1)))
    return np.convolve(ref,h)[:len(ref)]

def evidence(mic,ref):
    predicted=estimate(mic,ref)
    # Only complete frames at or beyond the calibration boundary can be emitted.
    def frames(x):
        return np.lib.stride_tricks.sliding_window_view(x,960)[::240]
    y=frames(mic-predicted)
    p=frames(predicted)
    corr=abs((y*p).sum(1))/np.sqrt(1+(y*y).sum(1)*(p*p).sum(1))
    spectra=np.fft.rfft((y-y.mean(1,keepdims=True))*np.hanning(960))
    power=abs(spectra)**2
    cleaned=np.zeros_like(spectra)
    for i in range(1,len(y)):
        floor=np.median(power[max(0,i-100):i],axis=0)
        cleaned[i]=spectra[i]*np.sqrt(np.maximum(0,1-2*floor/(power[i]+1e-9)))
    audio=np.fft.irfft(cleaned)*np.sqrt(8/3)
    energy=np.sqrt((audio**2).mean(axis=1))
    ac=np.fft.irfft(abs(np.fft.rfft(audio,2048))**2,2048)
    pitch=ac[:,60:321].max(axis=1)/(ac[:,0]+1e-9)
    spec=abs(cleaned)**2
    tone=spec.max(axis=1)/(spec.sum(axis=1)+1e-9)
    votes=[]
    armed=True
    edges=[]
    for i,rms in enumerate(energy):
        ms=i*10+40
        floor=np.median(energy[max(0,i-100):i]) if i else 0
        votes.append(bool(rms>max(90,2*floor) and pitch[i]>.4 and tone[i]<.55 and corr[i]<.3))
        if ms<1500:continue
        if armed and sum(votes[-5:])>=3:
            edges.append(ms)
            armed=False
        if not any(votes[-50:]):armed=True
    return edges

def prepare():
    rows=[]
    for item in json.loads(Path('experiments/interrupt-control/fixtures.json').read_text()):
        for file,digest in item['files'].items():
            if hashlib.sha256((root/file).read_bytes()).hexdigest()!=digest:
                raise ValueError('fixture mismatch')
        name=item['name']
        if name.startswith('ask'):
            mic=np.zeros(240000)
            clip=np.fromfile(root/next(iter(item['files'])),dtype='<i2').astype(float)/11
            mic[48000:48000+len(clip)]=clip
            ref=np.zeros_like(mic)
        else:
            mic,ref=stimulus(name).astype(float).T
        rows.append(dict(name=name,edges=evidence(mic,ref)))
    print(json.dumps(rows))

if __name__=='__main__':prepare()
