"""One host-only feasibility screen. No device I/O, network or audio output."""
from pathlib import Path
import ast, json, hashlib, datetime
import numpy as np
root=Path('.private')
lab=root/'eve-audio'
src=Path('scripts/duplex_lab.py')
# Use the repository's generator unchanged without importing USB dependencies.
tree=ast.parse(src.read_text())
tree.body=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in ('read','stimulus')]
exec(compile(tree,str(src),'exec'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def clock():return datetime.datetime.now(datetime.timezone.utc).isoformat()
# Estimate a fixed 32 ms linear echo path from the opening 1.5 seconds.
# No use of clean near speech, known echo delays or future samples in estimation.
def residual(mic,ref):
    n=768
    if not ref[:36000].any():return mic.copy()
    X=np.lib.stride_tricks.sliding_window_view(np.pad(ref[:36000],(n-1,0)),n)
    gram=np.zeros((n,n));rhs=np.zeros(n)
    for i in range(0,len(X),3000):
        a=X[i:i+3000].copy()
        gram+=a.T@a
        rhs+=a.T@mic[i:i+len(a)]
    h=np.linalg.solve(gram+np.eye(n)*np.trace(gram)/n*1e-5,rhs)
    return mic-np.convolve(ref,h[::-1],mode='full')[:len(mic)]
# A local provisional pause requires periodic energy above the recent floor.
# 40 ms causal frames, 10 ms hop, three of five. Exclude a pure tone.
def detect(x):
    frames=np.lib.stride_tricks.sliding_window_view(x,960)[::240].copy()
    frames-=frames.mean(axis=1,keepdims=True)
    energy=np.sqrt((frames**2).mean(axis=1))
    ac=np.fft.irfft(abs(np.fft.rfft(frames,2048))**2,2048)
    pitch=ac[:,60:321].max(axis=1)/(ac[:,0]+1e-9)
    spec=abs(np.fft.rfft(frames*np.hanning(960)))**2
    tone=spec.max(axis=1)/(spec.sum(axis=1)+1e-9)
    votes=[];edges=[];armed=True
    for i,rms in enumerate(energy):
        ms=i*10+40
        floor=np.median(energy[max(0,i-100):i]) if i else 0
        votes.append(bool(rms>max(90,2*floor) and pitch[i]>.4 and tone[i]<.55))
        if ms<1500:continue
        if armed and sum(votes[-5:])>=3:
            edges.append(ms);armed=False
        if not any(votes[-50:]):armed=True
    return edges
def score(edges,expected):
    delays=[]
    extras=edges.copy()
    for t,duration in expected:
        first=next((v for v in extras if t<=v<t+duration),None)
        delays.append(first-t if first is not None else None)
        if first is not None:extras.remove(first)
    return dict(edges=edges,delays=delays,extra=extras,
                passed=not extras and all(d is not None and d<300 for d in delays))
manifest=json.loads(Path('experiments/interrupt-control/fixtures.json').read_text())
cases={}
for item in manifest:
    name=item['name']
    for path,hashval in item['files'].items():assert sha(root/path)==hashval
    if name.startswith('ask'):
        x=np.zeros(240000)
        v=np.fromfile(root/'gate-c-voice'/(name+'.pcm'),dtype='<i2').astype(float)/11
        x[48000:48000+len(v)]=v
        cases[name]=(x,np.zeros_like(x),None,[(2000,len(v)/24)] if item['onsets'] else [])
    else:
        mic,ref=stimulus(name).astype(float).T
        archived=np.fromfile(root/('duplex-research/fd-'+name+'.pcm'),dtype='<i2').astype(float)
        assert len(archived)==len(mic)
        expected=list(zip(item['onsets'],[len(read('stop'))/24,len(read('follow'))/24]))
        cases[name]=(mic,ref,archived,expected)
report=dict(start=clock(),hashes={str(p):sha(p) for p in [src,Path(__file__),*[lab/(n+'.pcm') for n in ('stop','follow','sweep')]]},results={})
with (root/'control-once/early-scored').open('x') as f:f.write(report['start'])
for name,(mic,ref,post,expected) in cases.items():
    out=report['results'][name]={}
    for key,x in [('linear',residual(mic,ref)),('archived',post)]:
        if x is None:continue
        out[key]=score(detect(x),expected)
    print(name,out,flush=True)
report['end']=clock()
with Path('contracts/evidence/early-evidence.json').open('x') as f:
    json.dump(report,f,indent=2);f.write('\n')
