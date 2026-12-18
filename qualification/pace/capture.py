import sys,subprocess,time,tempfile
sys.path.insert(0,'scripts')
import gate_c as c
"""One USB-only 24 kHz stereo shadow recording, kept private on this machine."""
from pathlib import Path
import os,json,re,hashlib
import numpy as np
from dsp_ab import open_badge,ping,playback,receive,require,summary
from gate_d import read_trace

D=Path('.private/pace')
source=D
frames=1403
sha=lambda b:hashlib.sha256(b).hexdigest()

def collect(w):
    inputs=[source/f'{i}.pcm' for i in [65,414]]
    seal=json.loads((source/'seal.json').read_text())
    for f in inputs:
        assert sha(f.read_bytes())==seal[str(f)] and f.stat().st_size==450*960
    payload=b''.join(f.read_bytes() for f in inputs)
    tmp=tempfile.TemporaryDirectory()
    session=c.Session(Path('.private/gate-c-voice'),Path(tmp.name),physical=False)
    prompt=session.plan[33840][1]
    boot=ping(w)
    w.write(b'PVOL\n')
    require(w.readline().strip()==b'MMA1 VOLUME 80','Bad volume')
    with (D/'series.started').open('x') as out:out.write(sha(payload))
    w.timeout=4
    w.write(b'PFDCAPTURE\n')
    match=re.fullmatch(rb'MMA1 TEST ([0-9a-f]{8})',w.readline().strip())
    require(match and playback(w,match[1],payload),'Upload rejected')
    w.timeout=90
    metrics={}
    for _ in range(60):
        line=w.readline().strip()
        require(line and b'FDFAILED' not in line and b'ESP-ROM:' not in line,'Failed or rebooted')
        if not line.startswith(b'MMA1 '):continue
        name,*values=line.decode().split()[1:]
        print(name,values,flush=True)
        if name=='FDPROFILE':
            time.sleep(25.65)
            player=subprocess.Popen(['afplay',str(prompt)])
        if name=='STRACE':
            trace=read_trace(w,values)
            (D/'trace.json').write_text(json.dumps(trace))
        elif name=='FDSTAGES':
            rows=np.frombuffer(receive(w,int(values[0]),values[1]),'<u4').reshape(-1,10)
        elif name=='FDRESULT':
            require(int(values[0])==frames*1920,'Short result')
            raw=receive(w,frames*1920,values[1])
            (D/'pair.pcm').write_bytes(raw)
            break
        else:metrics[name]=list(map(int,values))
    else:raise RuntimeError('No capture')
    assert player.wait()==0
    require(ping(w)==boot,'Badge rebooted')
    x=np.frombuffer(raw,'<i2').reshape(-1,2).astype(float)
    report=dict(metrics=metrics,source=[seal[str(f)] for f in inputs],volume=80,
        pair=sha(raw),trace=sha((D/'trace.json').read_bytes()),timing=summary(rows),
        peaks=np.max(abs(x),axis=0).tolist(),frames=frames)
    (D/'capture.json').write_text(json.dumps(report,indent=2))
    assert len(rows)==frames and len(trace)>=frames and max(report['peaks'])<32760
    assert metrics['FDSCOPE'][1:]==[0,0] and metrics['MUTES']==metrics['FDLOSS']==[0,0,0]
    assert metrics['FDAFE'][1]==0 and metrics['FDDUCK'][0]==0
    assert metrics['FDRUN'][1]==900 and metrics['FDCPU']==[0,0,1]
    assert all(r[0]==20*(j+1) for j,r in enumerate(trace))
    print('Synchronized capture verified')

if __name__=='__main__':
    os.umask(0o077)
    with open_badge() as w:collect(w)
