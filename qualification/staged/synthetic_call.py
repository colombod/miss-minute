from frame import read_record
from anchor import sustained,Player
import sys
sys.path.insert(0,"scripts")
import gate_c as c
from gate_d import ping,open_badge,BASE,volume,require
def ready(w):
    b=ping(w)
    for i in range(40):
        w.write(b'PNET\n')
        if b'MMA1 NET 1 1 1' in w.read(4096):break
        time.sleep(2)
    else:raise RuntimeError('No network')
    require(volume(w)==80,'Volume changed')
    return b
import json,time,tempfile
from pathlib import Path
import numpy as np
root=Path(__file__).parent
dtype=np.dtype([('mic','<i2',160),('speaker','<i2',240),('ref','<u2',2),('low','<u2'),('cuts','<u2'),('ms','<u4'),('flags','<u4'),('selected','<u4'),('receipt','<u4')])
assert dtype.itemsize==824
with tempfile.TemporaryDirectory() as work:
    s=c.Session(BASE/'.private/gate-c-voice',Path(work),physical=False)
    prompts=[1,2,4,5,6]
    for k in prompts:print(k,s.manifest['ask'+str(k)]['text'])
    if sys.argv[-1]!='--once':
        with Player(root,[str(s.plan[c.STARTS[k-1]][1]) for k in prompts]):
            print('all five prompts ready')
        sys.exit(0)
    if not __debug__ or not (root/'reserved').exists():
        raise RuntimeError('Private one-shot wrapper required')
    frames=np.zeros(7500,dtype)
    played=[];anchors=[];meta=[];n=0;last=0;voice=0;begin=0;phase=0
    with Player(root,[str(s.plan[c.STARTS[k-1]][1]) for k in prompts]) as player, open_badge() as w:
        b=ready(w)
        print('Ready',flush=True)
        w.timeout=22
        header=(root/'auth.private').read_bytes()
        assert 8<len(header)<3071 and header.startswith((b'Cookie: ',b'x-vercel-trusted-oidc-idp-token: ')) and all(32<=v<127 for v in header)
        import re
        host=(root/'host.private').read_text().strip()
        match=re.fullmatch(r'miss-minute-agent-([a-z0-9]{9})-wintermute-team[.]vercel[.]app',host)
        if not match:raise ValueError('Expected a verified deployment host')
        w.write(b'PSTAGE '+match[1].encode('ascii')+b'\n'+header+b'\n')
        del header
        for _ in range(12):
            raw=w.read_until(b'\n',256)
            if not raw: raise RuntimeError('No stage response')
            if raw.strip() in [b'MMA1 DIAG 1',b'MMA1 DIAG 2']:
                print('Badge stage failure category',int(raw.split()[-1]),flush=True)
                continue
            if raw.strip()==b'MMA1 STAGE 1':break
            if raw.strip()==b'MMA1 STAGE 0':raise RuntimeError('Device rejected stage')
            if raw.strip() and not raw.startswith((b'I (',b'W (',b'E (',b'\x1b[')):
                raise RuntimeError('Unexpected stage record bytes='+str(len(raw)))
            print('Stage preamble bytes',len(raw),flush=True)
        else:raise RuntimeError('No stage verification')
        assert ping(w)==b
        w.timeout=9
        print('Staged WebSocket verified',flush=True)
        with (root/'started').open('x') as out:out.write(str(b))
        w.write(b'PONCE '+b.split()[2]+b'\n')
        stopped=False
        try:
            while True:
                try:
                    line=read_record(w,n)
                except BaseException:
                    if n:
                        rows=frames[:n]
                        np.savez(root/'partial.npz',**{k:rows[k] for k in ('ref','low','cuts','ms','flags','selected','receipt')})
                        print('last ms, cuts, blocked, selected',*[int(rows[k][-1]) for k in ('ms','cuts','flags','selected')],flush=True)
                    raise
                if line==b'banner':continue
                if line.startswith(b'MMA1 SAMPLE ') and not n:print('Synthetic uplink only, local classifier active',flush=True)
                if not line.startswith(b'MMA1 SAMPLE '):
                    if line.startswith(b'MMA1 '):print(line,flush=True);meta.append(line.decode())
                    if line.startswith(b'MMA1 METEREND '):break
                    continue
                assert int(line.split()[-1])==n+1
                raw=w.read(dtype.itemsize)
                if len(raw)!=dtype.itemsize:raise RuntimeError(f'short sample {n} bytes={len(raw)}')
                frames[n]=np.frombuffer(raw,dtype=dtype)[0]
                f=frames[n];n+=1
                if stopped:continue
                if n%500==0:print('elapsed',n/50,'cuts',int(f['cuts']),'phase',phase,flush=True)
                if n>=7300:
                    w.write(b'!');stopped=True;continue
                if n>last+15 and max(f['ref'])>=20:
                    if not voice:begin=n
                    voice+=1;end=n
                launch=False
                if not phase:launch=n>=145
                elif phase in (1,3):
                    # Wait for counting to be established, then talk over the next voiced word.
                    launch=voice>=60 and n-begin>=260 and sustained(frames,n,begin-1)
                elif phase in (2,4):
                    launch=voice>=6 and n-end>=93 and n>last+120
                    # Continue the original five prompts even if a question
                    # goes unanswered. Never reopen the badge connection.
                    if n>last+650 and (not voice or n-end>150):
                        print('answer timeout',phase,n*20,flush=True)
                        launch=True
                if launch:
                    k=prompts[phase];x,path=s.plan[c.STARTS[k-1]]
                    print('asking',k,n*20,flush=True)
                    if k in (2,5):
                        anchors.append(dict(prompt=k,tick=n,ref=frames['ref'][n-5:n].ravel().tolist()))
                    assert w.write(str(k).encode('ascii'))==1
                    player.play(k)
                    played.append((k,n*20,x));phase+=1;last=n+len(x)//480
                    voice=0;begin=0
                elif (phase==5 and voice>5 and n-end>=280) or (n>last+1000 and not voice) or (phase in (1,3) and voice and n-end>350) or n>=7300:
                    w.write(b'!');stopped=True
        finally:
            if not stopped:w.write(b'!')

    rows=frames[:n]
    np.savez(root/'telemetry.npz',**{k:rows[k] for k in ('ref','low','cuts','ms','flags','selected','receipt')})
    if not n:raise RuntimeError('No samples')
    rows['speaker'].copy().tofile(root/'reply.s16')
    assert not np.any(rows['mic'][:,1:]) and set(np.unique(rows['mic'][:,0]))<={0,1}
    ref=rows['ref'].ravel()
    edge=next(x for x in meta if x.startswith("MMA1 LIVELOW ")).split()
    low=[int(v) for v in edge[3:] if int(v)]
    print("TX mute count",edge[2],flush=True)
    cuts=(np.flatnonzero(np.diff(rows['cuts'],prepend=0)>0)*20).tolist()
    # Keep continuity metrics only. Never persist raw room audio.
    dead=np.all(rows['mic']==0,axis=1)
    spans=np.diff(np.flatnonzero(np.r_[True,~dead,True]))-1
    capture=dict(frames=n,allZeroFrames=int(dead.sum()),longestZeroMs=20*int(max(spans)),
                 largestFrameIntervalMs=int(np.diff(rows['ms'].astype(int)).max(initial=0)))
    report=dict(capture=capture,meta=meta,frames=n,low=low,cuts=cuts,observations=[],anchors=anchors)
    report['observations']=[{'prompt':k,'triggerMs':t} for k,t,x in played]
    report['uplink']='synthetic only'
    (root/'report.json').write_text(json.dumps(report,indent=2))
    print(report['capture'],cuts,flush=True)
