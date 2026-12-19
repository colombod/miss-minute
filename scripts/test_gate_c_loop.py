"""Non-hardware integration check for the closed-vocabulary conversation rig."""
import os
import subprocess
import tempfile
from pathlib import Path
import numpy as np
from gate_c import verify_handoff, Session, STARTS, TICKS, BASE, require

def test_local():
    voice=BASE/'.private/gate-c-voice'
    env=dict(PATH=os.environ['PATH'],GATE_C_VOICE=str(voice))
    with tempfile.TemporaryDirectory() as tmp:
        s=Session(voice,Path(tmp),physical=False)
        x=np.zeros(TICKS*480,dtype='<i2')
        for at in STARTS:
            clip=s.plan[at][0]
            offset=(at+300)*24
            x[offset:offset+len(clip)]=clip//4
        data=subprocess.check_output(['node','--input-type=module','-e',"""
          import {convert} from './backend/lib/ima.mjs'
          import fs from 'node:fs'
          const x=fs.readFileSync(0)
          for(let i=0;i<x.length;i+=960)
            process.stdout.write(convert(Buffer.concat([Buffer.of(0),x.subarray(i,i+960)]),true))
        """],input=x.tobytes(),env=env)
        wire=np.frombuffer(data,'u1').reshape(-1,244).copy()
        with subprocess.Popen(['node','backend/test/gate-c-host.mjs','--virtual-clock'],stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE,env=env,cwd=BASE) as host:
            require(host.stdout.readline()==b'READY\n','Failed to start')
            for i in range(0,TICKS,3):
                for j in range(i,i+3):
                    soft=any(t+360<=j*20<t+1100 for t in (STARTS[1],STARTS[4]))
                    if not soft and j>=13 and s.flags[j-13]&1:
                        wire[j,0]=13
                    wire[j,-1]|=(11 if soft else 8)<<4
                host.stdin.write(wire[i:i+3].tobytes()+bytes([s.command(i)]))
                host.stdin.flush()
                out=host.stdout.read(732)
                require(len(out)==732,'Early host shutdown')
                s.receive(host.stdout,i,out)
            host.stdin.close()
            require(host.wait(timeout=5)==0,'Failed host')
            print('epochs and resumes',[v for v in s.events if v[1]!='word'])
            require([v for _,k,v in s.events if k=='input']==list(range(1,8)),'Missed request')
            require(len([v for _,k,v in s.events if k=='epoch'])==3,'Missing replacement')
            spoken=[int(v) for _,k,v in s.events if k=='word' and v.isdigit()]
            # Both cuts arrive before the following number is offered.
            require(spoken==list(range(1,51)),'Unexpected generated count')
            require([v for _,k,v in s.events if k=='checkpoint']==[8,15],'Incorrect checkpoint')
            require([v for _,k,v in s.events if k=='overshoot']==[51],'Missing extra word')
            require(s.late>1000,'Retired provider not exercised')
            require(s.duplicates==0,'Repeated samples')
            verify_handoff(dict(events=s.events,recognized=s.recognized))

if __name__=='__main__':test_local()
