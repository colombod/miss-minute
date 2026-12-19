"""Non-hardware integration check for the closed-vocabulary conversation rig."""
import os,ctypes,json
import subprocess
import tempfile
from pathlib import Path
import numpy as np
from gate_c import verify_handoff, Session, STARTS, TICKS, BASE, require

def test_local():
    badge=ctypes.CDLL(str(BASE/'.private/embedded-interrupt/virtual.dylib'))
    badge.receive_frame.argtypes=[ctypes.c_char_p]
    paused=[]
    credits=[]
    was_held=False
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
                    response=badge.render_frame(int(soft))
                    require(response>=0,f'Controller fault {response} at {j}')
                    held=bool(response&256)
                    if held and not was_held:paused.append(j)
                    was_held=held
                    age=response&255
                    if age:credits.append(j-age)
                    wire[j,0]=age
                    wire[j,-1]|=(11 if held else 8)<<4
                host.stdin.write(wire[i:i+3].tobytes()+bytes([s.command(i)]))
                host.stdin.flush()
                out=host.stdout.read(732)
                require(len(out)==732,'Early host shutdown')
                s.receive(host.stdout,i,out)
                for k in range(3):
                    code=badge.receive_frame(out[k*244:(k+1)*244])
                    require(code==0,f'RX fault {code} at {i+k}')
            host.stdin.close()
            require(host.wait(timeout=5)==0,'Failed host')
            print('epochs and resumes',[v for v in s.events if v[1]!='word'])
            require(len(paused)==2,'Missing or excess holds')
            require(credits==sorted(set(credits)),'Replayed credit')
            require([v for _,k,v in s.events if k=='input']==list(range(1,8)),'Missed request')
            require(len([v for _,k,v in s.events if k=='epoch'])==3,'Missing replacement')
            spoken=[int(v) for _,k,v in s.events if k=='word' and v.isdigit()]
            # The server may generate the next number while a local hold is
            # pending. Preserve generated and credited sequences separately.
            print('generated',spoken,'holds',paused)
            require([v for _,k,v in s.events if k=='checkpoint']==[8,15],'Incorrect checkpoint')
            require([v for _,k,v in s.events if k=='overshoot']==[51],'Missing extra word')
            require(s.late>1000,'Retired provider not exercised')
            require(s.duplicates==0,'Repeated samples')
            verify_handoff(dict(events=s.events,recognized=s.recognized))
            words=[(t,v) for t,k,v in s.events if k=='word']
            delivered=[]
            dropped=[]
            credited=set(credits)
            cuts=[t for t,k,v in s.events if k=='cut']
            for at,key in words:
                clip=s.clips[key]
                padded=np.pad(clip,(0,(-len(clip))%480))
                voiced=np.flatnonzero(np.max(abs(padded.reshape(-1,480)),axis=1)>65)+at+3
                receipts=sum(int(n in credited) for n in voiced)
                ratio=receipts/len(voiced)
                print('word',key,at,receipts,round(ratio,3))
                if not receipts:
                    require(key.isdigit() and any(p-20<=at<=cut for p,cut in zip(paused,cuts)),
                            'Unaccounted skipped word '+key)
                    dropped.append([key,at])
                else:
                    require(receipts>=7 and ratio>=.9,'Incomplete playback for '+key)
                    delivered.append([key,receipts,ratio])
            require([int(w[0]) for w in delivered if w[0].isdigit()]==list(range(1,51)),
                    'Credited count skipped or repeated')
            require([w[0] for w in delivered if not w[0].isdigit()]==['reply2','reply3','reply5','reply7'],
                    'Missing or out-of-order answer')
            report=dict(provenance='Scripted interruption requests and local deterministic provider. No acoustic evidence.',
                        generated=spoken,dropped=dropped,frames=TICKS,pauses=paused,events=[e for e in s.events if e[1]!='word'],credits=delivered,
                        duplicates=s.duplicates,staleChallenges=s.late,recognized=s.recognized)
            (BASE/'contracts/evidence/recovery-conversation.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':test_local()
