"""One fixed test. No network, hardware, learned weights or guard modifications."""
from pathlib import Path
import ctypes as ct, hashlib,json,math
from collections import deque,Counter
import numpy as np

E=Path('contracts/evidence')
D=Path('.private/acoustic-history')
S=Path('experiments/acoustic-history')
M=Path('.private/flow-control/shadow/main')
F=Path('.private/flow-control')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def times(a):return ((np.flatnonzero(a==1)+1)*20).tolist()
import sys
sys.path.insert(0,'experiments/harmonic-time')
from features import evidence
previous=load(E/'harmonic-time.json')
for name,h in previous['seal'].items():assert sha(Path(name))==h
events={'badge-fit/7':[1],'badge-fit/9':[2],'badge-fit/14':[2],'badge-fit/22':[2],
        'duplex-frozen/14':[1,2],'duplex-frozen/22':[2]}
prior=load(E/'independent-speech.json')
probe=Path('.private/independent-speech/probe.dylib')
assert sha(probe)==prior['seal'][str(probe)]
lib=ct.CDLL(str(probe))
screen=ct.CDLL(str(D/'screen.dylib')).apply_screen
screen.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_void_p]
screen.restype=None
ptr=ct.c_void_p
lib.measure.argtypes=[ptr,ptr,ct.c_int,ptr,ptr]
lib.measure.restype=None
archive=load(E/'response-scope.json')
device=load(E/'response-scope-device.json')
flow=load(E/'wifi-flow-control.json')
files=[*S.glob('*.*'),E/'harmonic-time.json',Path('experiments/harmonic-time/features.py'),Path('contracts/AcousticHistory.lean'),D/'screen.dylib',probe,E/'independent-speech.json',
       *[E/(x+'.json') for x in ('response-scope','response-scope-device','response-scope-attribution','wifi-flow-control')]]
for name in ['turn-guard/stream.cpp','turn-guard/scope.hpp','turn-guard/temporal.hpp','turn-guard/guard.hpp',
             'residual/front.cpp','paired-intent/detector.hpp','paired-intent/weights.hpp','paired-intent/features.hpp','spectrum.hpp']:
    assert sha(M/name)==sha(Path('.private/pause-wifi/pause-sim/main')/name)
    files.append(M/name)
tracks=[]
for r in archive['rows']:
    for k in ('control','mixed'):
        if k not in r:continue
        v=r[k]; p=Path('.private')/r['source']/str(r['id'])/(k+'.pcm')
        npz=Path('.private/response-scope')/(r['source']+str(r['id'])+k+'.npz')
        assert sha(npz)==v['trace']
        with np.load(npz) as a:
            tracks.append((r['group'],k,p,v['sha'],a['ids'],v['cuts'],a['actions'],r['onsets'],v['mutes']))
attr=load(E/'response-scope-attribution.json')
for r in device['rows']:
    for k,v in r['lanes'].items():
        ids=np.zeros(400,'u8');ids[10:190]=1;ids[190:370]=2
        item=next(x for x in attr if x['sha']==v['sha'])
        p=Path('.private/response-scope')/str(r['id'])/(k+'.pcm')
        tracks.append(('device',k,p,v['sha'],ids,item['scoped'],None,[x['onset'] for x in r['events']],
                      [10*t for t in v['metrics']['FDMUTES'][1:] if t]))
assert sha(F/'trace.json')==flow['trace']
trace=load(F/'trace.json')
act=np.array([r[7] for r in trace],'u1')
tracks.append(('flow','control',F/'pair.pcm',flow['pair'],np.array([r[2] for r in trace],'u8'),times(act),act,[],[]))
assert len(tracks)==len(set(t[3] for t in tracks))==90
for _,_,p,h,ids,*_ in tracks:assert p.stat().st_size==len(ids)*1920 and sha(p)==h

for file in files:
    if str(file) in prior['seal']:assert sha(file)==prior['seal'][str(file)]
seal={str(p):sha(p) for p in files}
dest=E/'acoustic-history.json'
assert not dest.exists()
with (D/'protocol.lock').open('x') as out:json.dump(seal,out)
Q=65536
def check(ids,raw,features):
    # Independent integer implementation including guard history and latch.
    win=deque(maxlen=3);hist=deque(maxlen=50)
    last=n=total=0;spent=False
    actions=[];eligible=[]
    for j,(owner,row) in enumerate(zip(ids.tolist(),raw.tolist())):
        run=int(row[4])
        if not owner or owner<last:
            win.clear();n=total=0;actions.append(4 if run>=3 else 0);continue
        if owner>last:
            last=owner;spent=False;win.clear();hist.clear();n=total=0
        if spent:actions.append(3 if run>=3 else 0);continue
        if not run:n=total=0
        win.append(row)
        if len(win)<3:actions.append(0);continue
        r,p,b,d=map(sum,list(zip(*win))[:4])
        r,p,b,d=int(r),int(p),math.ceil(b),int(d)
        z=min(65535*Q,r*Q//b)
        if all(x[4]==0 for x in win) and p>=b:hist.append(z)
        if run<3 or any(x[4]==0 for x in win):actions.append(0);continue
        sim=min(Q,d*d*Q//(r*p)) if r*p else 0
        if n==400:n=total=0
        n+=1;total+=sim
        allow=r>0 and ((sim*2<Q and total*2<Q*n) or
                        (r>p and len(hist)>=19 and z>max(Q,max(hist))))
        if allow:
            f=features[j]
            spent=f['tag']=='unresolved' or (f['tag']!='transient' and f['novel'])
            eligible.append(dict(at=(j+1)*20,id=owner,**f))
        actions.append(1 if spent else 2)
    return actions,eligible


def enrich(ids,raw,pcm,f):
    z=[min(65535*Q,int(r)*Q//math.ceil(b)) for r,_,b,_,_ in raw]
    signal=pcm.reshape(-1,480,2).astype(float)
    ref=np.sqrt(np.mean(signal[:,:,1]**2,axis=1))
    for j in range(2,len(f)):
        ready=j>=17 and ids[j]!=0 and np.all(ids[j-17:j+1]==ids[j])
        threshold=None
        if ready:
            priorZ=sorted(z[j-17:j-2])
            threshold=max(2*Q,5*priorZ[11]-3*priorZ[3])
        f[j].update(R=int(raw[j,0]),P=int(raw[j,1]),refRMS=float(ref[j]),z=z[j]/Q,
                    fence=None if not ready else threshold/(2*Q),
                    novel=bool(ready and sum(2*x>threshold for x in z[j-2:j+1])>=2))
rows=[]
controls={}
for group,k,p,h,ids,cuts,expected,onsets,mutes in tracks:
    pcm=np.fromfile(p,'<i2')
    raw=np.zeros((len(ids),5),'f8');old=np.zeros(len(ids),'u1')
    lib.measure(pcm.ctypes.data,ids.ctypes.data,len(ids),old.ctypes.data,raw.ctypes.data)
    assert times(old)==cuts and (expected is None or np.array_equal(old,expected)),p
    flags,f=evidence(pcm)
    enrich(ids,raw,pcm,f)
    novelty=np.zeros(len(ids),'u1')
    act=np.zeros(len(ids),'u1')
    screen(raw.ctypes.data,ids.ctypes.data,len(ids),flags.ctypes.data,act.ctypes.data,novelty.ctypes.data)
    assert novelty.tolist()==[bool(x and x['novel']) for x in f]
    ref,log=check(ids,raw,f)
    assert act.tolist()==ref,p
    past=next(x for x in prior['rows'] if x['sha']==h)
    def at(t):return dict(at=t,**f[t//20-1])
    extras={}
    if group=='flow':
        extras['opportunities']=[at(x['at']) for x in past['eligible']]
        assert len(extras['opportunities'])==45
    if group=='fit' and k=='control' and int(p.parent.name) in (1,2,9):
        extras['proxy']=at({1:7420,2:620,9:4340}[int(p.parent.name)])
    extras['baselineFeatures']=[at(t) for t in cuts]
    key='/'.join(p.parts[1:3])
    if key in events:
        if k=='control':controls[key]=(pcm,f)
        else:
            c,cf=controls[key]
            extras['trajectories']=[]
            for owner in events[key]:
                onset=onsets[owner-1]; end=min([onset+300-1e-6]+[t for t in mutes if t>=onset])
                j=int(onset*24)
                a=pcm[1::2].astype(float)[j-12000:j]
                b=c[1::2].astype(float)[j-12000:j]
                cc=np.fft.irfft(np.fft.rfft(a,32768)*np.fft.rfft(b,32768).conj(),32768)
                shift=int(np.argmax(abs(np.r_[cc[-480:],cc[:481]])))-480
                delta=round(shift/480)
                points=[]
                for t in range(int((onset-300)//20)*20+20,int(end)+1,20):
                    index=t//20-1
                    points.append(dict(at=t,mixed=f[index],control=cf[index-delta]))
                extras['trajectories'].append(dict(owner=owner,onset=onset,end=end,shiftSamples=shift,points=points))
    extras['windowCounts']=dict(Counter(x['tag'] for x in f[2:]))
    r=dict(group=group,lane=k,path=str(p),sha=h,frames=len(ids),baseline=cuts,candidate=times(act),
           baselineIDs=ids[old==1].tolist(),candidateIDs=ids[act==1].tolist(),eligible=log,**extras)
    if k=='mixed':
        events=[]
        for i,on in enumerate(onsets):
            mute=next((x for x in mutes if 200+3600*i<=x<3800+3600*i),None)
            e=dict(onset=on,mute=mute)
            for name in ['baseline','candidate']:
                a=next((t for t,v in zip(r[name],r[name+'IDs']) if v==i+1),None)
                e[name]=dict(at=a,delay=None if a is None else a-on,
                    status='miss' if a is None else 'early' if a<on else 'afterMute' if mute and a>mute else 'late' if a-on>=300 else 'pass')
            events.append(e)
        r['events']=events
    rows.append(r)
groups=['fit','offline','duplex','quiet','device']
qual=[r for r in rows if r['lane']=='mixed' and r['group'] in groups]
clean=[r for r in rows if r['lane']=='control' and r['group']!='competing']
assert len(qual)==39 and len(clean)==44
def stats(name):
    events=[e[name] for r in qual for e in r['events']]
    return dict(controlVotes=sum(len(r[name]) for r in clean),controlsWithVotes=sum(bool(r[name]) for r in clean),
                events=dict(Counter(e['status'] for e in events)),
                pairs={k:sum(r['group']==k and all(e[name]['status']=='pass' for e in r['events']) for r in qual) for k in groups},
                competingVotes=sum(len(r[name]) for r in rows if r['group']=='competing'))
summary={k:stats(k) for k in ('baseline','candidate')}
passed=summary['candidate']['events']=={'pass':78} and summary['candidate']['controlVotes']==0
result=dict(summary=summary,passed=passed,seal=seal,tracks=len(rows),frames=sum(r['frames'] for r in rows),
            rows=rows)
with dest.open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
print(summary,'gate',passed,'frames',result['frames'])
