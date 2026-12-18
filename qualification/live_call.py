import sys
sys.path.insert(0,"scripts")
from stop_evidence import reference_stop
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
from acoustic import correlate,rising
import json,time,subprocess,tempfile,sys
from pathlib import Path
import numpy as np
root=Path(__file__).parent
dtype=np.dtype([('mic','<i2',160),('speaker','<i2',240),('ref','<u2',2),('low','<u2'),('cuts','<u2'),('ms','<u4'),('flags','<u4'),('selected','<u4'),('receipt','<u4')])
assert dtype.itemsize==824
with tempfile.TemporaryDirectory() as work:
    s=c.Session(BASE/'.private/gate-c-voice',Path(work),physical=False)
    prompts=[1,2,4,5,6]
    for k in prompts:print(k,s.manifest['ask'+str(k)]['text'])
    if sys.argv[-1]!='--once':sys.exit(0)
    frames=np.zeros(7500,dtype)
    played=[];players=[];meta=[];n=0;last=0;voice=0;begin=0;phase=0
    with open_badge() as w:
        b=ready(w)
        print(b,flush=True)
        w.timeout=22
        with (root/'started').open('x') as out:out.write(str(b))
        w.write(b'PONCE '+b.split()[2]+b'\n')
        stopped=False
        try:
            while True:
                line=w.readline().strip()
                if not line:raise RuntimeError('No diagnostic response')
                if not line.startswith(b'MMA1 SAMPLE '):
                    if line.startswith(b'MMA1 '):print(line,flush=True);meta.append(line.decode())
                    if line.startswith(b'MMA1 METEREND '):break
                    continue
                assert int(line.split()[-1])==n+1
                frames[n]=np.frombuffer(w.read(dtype.itemsize),dtype=dtype)[0]
                f=frames[n];n+=1
                if stopped:continue
                if n%500==0:print('elapsed',n/50,'cuts',int(f['cuts']),'phase',phase,flush=True)
                if n>last+15 and max(f['ref'])>=20:
                    if not voice:begin=n
                    voice+=1;end=n
                launch=False
                if not phase:launch=n>=145
                elif phase in (1,3):
                    # Wait for counting to be established, then talk over the next voiced word.
                    launch=voice>=60 and n-begin>=260 and end==n and min(f['ref'])>20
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
                    players.append(subprocess.Popen(['afplay',str(path)]))
                    played.append((k,n*20,x));phase+=1;last=n+len(x)//480
                    voice=0;begin=0
                elif (phase==5 and voice>5 and n-end>=280) or (n>last+1000 and not voice) or (phase in (1,3) and voice and n-end>350) or n>=7300:
                    w.write(b'!');stopped=True
        finally:
            if not stopped:w.write(b'!')
    assert all(p.wait()==0 for p in players)
    rows=frames[:n]
    np.savez(root/'telemetry.npz',**{k:rows[k] for k in ('ref','low','cuts','ms','flags','selected','receipt')})
    if not n:raise RuntimeError('No samples')
    rows['speaker'].copy().tofile(root/'reply.s16')
    mic=rows['mic'].ravel().astype(float)
    ref=rows['ref'].ravel()
    edge=next(x for x in meta if x.startswith("MMA1 LIVELOW ")).split()
    low=[int(v) for v in edge[3:] if int(v)]
    print("TX mute count",edge[2],flush=True)
    cuts=(np.flatnonzero(np.diff(rows['cuts'],prepend=0)>0)*20).tolist()
    report=dict(meta=meta,boot=b.decode(),frames=n,low=low,cuts=cuts,observations=[])
    for k,t,x in played:
        a=x[::3].astype(float)
        segment=mic[t*8:t*8+len(a)+8000]
        if len(segment)<len(a):continue
        offset,confidence=correlate(segment,a)
        onset=t+offset
        i=int(onset//10)
        before=float(np.median(ref[i-20:i]))
        event=dict(prompt=k,start=t,onset=float(onset),confidence=float(confidence),before=before)
        if k in (2,5):
            duck=next((v for v in low if onset<=v<onset+2500),None)
            cut=next((v for v in cuts if onset<=v<onset+2500),None)
            quiet=next((j*10 for j in range(duck//10,i+250) if len(ref[j:j+10])==10 and max(ref[j:j+10])<max(2,before*.16)),None) if duck else None
            event['electrical']=reference_stop(ref,onset,duck,cut)
            event.update(overlap=bool(max(ref[i-2:i+3])>10 and before>5),duck=None if not duck else duck-onset,quiet=None if not quiet else quiet-onset,cut=None if not cut else cut-onset)
        report['observations'].append(event);print(event)
    (root/'report.json').write_text(json.dumps(report,indent=2))
