"""One fixed test. No network, hardware, learned weights or guard modifications."""
from pathlib import Path
import ctypes as ct, hashlib,json,math,bisect
from collections import deque,Counter
import numpy as np

E=Path('contracts/evidence')
D=Path('.private/independent-speech')
S=Path('experiments/independent-speech')
M=Path('.private/flow-control/shadow/main')
F=Path('.private/flow-control')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def times(a):return ((np.flatnonzero(a==1)+1)*20).tolist()
lib=ct.CDLL(str(D/'probe.dylib'))
ptr=ct.c_void_p
lib.measure.argtypes=[ptr,ptr,ct.c_int,ptr,ptr]
lib.screen.argtypes=[ptr,ptr,ct.c_int,ptr,ptr,ct.c_int,ptr]
lib.measure.restype=lib.screen.restype=None
archive=load(E/'response-scope.json')
device=load(E/'response-scope-device.json')
flow=load(E/'wifi-flow-control.json')
files=[*S.glob('*.*'),Path('contracts/IndependentSpeech.lean'),D/'probe.dylib',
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
seal={str(p):sha(p) for p in files}
dest=E/'independent-speech.json'
assert not dest.exists()
with (D/'protocol.lock').open('x') as out:json.dump(seal,out)
Q=65536
def check(ids,raw,grid,bounds):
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
            i=bisect.bisect_left(grid,b)
            u=bounds[i] if i<len(grid) else None
            spent=u is not None and r>u
            eligible.append(dict(at=(j+1)*20,id=owner,R=r,B=b,U=u,passed=spent))
        actions.append(1 if spent else 2)
    return actions,eligible

cal={}; samples=[];calCount=0
for group,k,p,h,ids,cuts,expected,onsets,mutes in tracks:
    pcm=np.fromfile(p,'<i2')
    raw=np.zeros((len(ids),5),'f8');act=np.zeros(len(ids),'u1')
    lib.measure(pcm.ctypes.data,ids.ctypes.data,len(ids),act.ctypes.data,raw.ctypes.data)
    assert times(act)==cuts and (expected is None or np.array_equal(act,expected)),p
    samples.append((raw,act))
    if group=='fit' and k=='control':
        calCount+=1
        for j in range(2,len(ids)):
            if not ids[j] or not ids[j]==ids[j-1]==ids[j-2]:continue
            b=math.ceil(sum(raw[j-2:j+1,2]));r=int(sum(raw[j-2:j+1,0]))
            cal[b]=max(cal.get(b,0),r)
assert calCount==12
full=sorted(cal)
maximum=0;grid=[];bounds=[]
for i,b in enumerate(full):
    maximum=max(maximum,cal[b])
    if i+1==len(full) or cal[full[i+1]]>maximum:
        grid.append(b);bounds.append(maximum)
assert all(bounds[bisect.bisect_left(grid,b)]>=v for b,v in cal.items())
g=np.array(grid,'u8');u=np.array(bounds,'u8')
rows=[]
for (group,k,p,h,ids,cuts,_,onsets,mutes),(raw,old) in zip(tracks,samples):
    act=np.zeros(len(ids),'u1')
    lib.screen(raw.ctypes.data,ids.ctypes.data,len(ids),g.ctypes.data,u.ctypes.data,len(g),act.ctypes.data)
    ref,log=check(ids,raw,grid,bounds)
    assert act.tolist()==ref,p
    r=dict(group=group,lane=k,path=str(p),sha=h,frames=len(ids),baseline=cuts,candidate=times(act),
           baselineIDs=ids[old==1].tolist(),candidateIDs=ids[act==1].tolist(),eligible=log)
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
            calibration=dict(grid=grid,bounds=bounds),rows=rows)
with dest.open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
print(summary,'gate',passed,'frames',result['frames'],'grid',len(grid))
