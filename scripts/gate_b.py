"""Measure physical speaker drive during externally played speech. No provider keys."""
from stop_evidence import reference_stop
import hashlib
import json
import sys
import time
import tempfile
from pathlib import Path
import numpy as np
from acoustic import correlate, open_badge, ping, run, stimuli, BASE
from gate_a import inspect, require, volume

def measure(rows, checks, plan, noise, *, noise_locator=None):
    result=inspect(rows,checks)
    ref=rows['ref'].ravel().astype(float)
    mic=rows['mic'].ravel().astype(float)
    windows=[]
    for at,(x,_) in plan.items():
        segment=mic[at*8:at*8+len(x)//3+8000]
        if noise and noise_locator is not None:
            offset,confidence=noise_locator(segment,x)
        else:
            offset,confidence=correlate(segment,x[::3].astype(float))
        onset=at+offset
        i=int(onset//10)
        before=float(np.median(ref[i-20:i]))
        def match(events):
            return next((t for t in events if onset<=t<onset+1200),None)
        duck=match(result['ducks'])
        cut=match(result['cuts'])
        evidence=reference_stop(ref,onset,duck,cut)
        low=evidence['transition']
        # No return of full gain before the remote cancellation.
        rebound=evidence["status"]=="rebound"
        if cut is not None and low is not None and low<cut:
            rebound=bool(np.any(ref[low//10:cut//10]>=max(3,before*.16)))
        def delay(t):
            return None if t is None else t-onset
        window=dict(stopEvidence=evidence,rebound=rebound,at=at,onset=onset,confidence=float(confidence),before=before,
                    duck=delay(duck),cut=delay(cut),low=delay(low))
        print(window,flush=True)
        windows.append(window)
    result.update(windows=windows,noise=noise)
    return result

def check(r,elf,*,wireless=False):
    m=r['telemetry']
    n=960 if r['noise'] else (8610 if wireless else 5550)
    require(m['ROOMELF']==elf and m['ROOMVOL']==[80,80], 'Build or gain mismatch')
    require(m['ROOMEND'][:2]==[n,1] and m['ROOMTIME'][1:]==[0,0], 'Session or playback failure')
    require(m['FDLOSS']==[0,0,0] and m['FDCPU']==[0,0,1] and m['ROOMCLIP']==[0,0,0],
            'Clipping or queue fault')
    require(m['FDAFE'][1]==0 and m['FDRUN'][0]>=2*n and m['FDAFE'][0]>=n*320//512-4,
            'Capture or AFE failure')
    require(r['played']>=.35*n and r['mic_rms']>5 and r['ref_mean']>5,'Insufficient overlap')
    w=r['windows']
    if wireless:
        start,period=(3000,5400) if r['noise'] else (4200,8400)
        require(all(t['at']==start+i*period for i,t in enumerate(w)),'Wrong stimulus schedule')
    require(len(w)==(3 if r['noise'] else 20) and
            all(t['confidence']>=10 and t['before']>5 and t['at']<=t['onset']<=t['at']+1000 for t in w),
            'Unverified external stimulus')
    require(m['FDDUCK'][0]==len(r['ducks']) and m['ROOMEND'][2]==len(r['cuts']),'Counter mismatch')
    if r['noise']:
        require(not r['ducks'] and not r['cuts'],'Noise attenuated or cut playback')
        return
    require(len(r['cuts'])==20 and all(t['cut'] is not None and t['duck'] is not None and
            0<=t['duck']<=t['cut']<1200 for t in w),'Missing or unexpected cancellation')
    require(all(any(t['onset']<=d<t['onset']+2000 for t in w) for d in r['ducks']),
            'Unintended attenuation outside speech')
    require(not any(t['rebound'] for t in w),'Output resumed before cancellation')
    require(sum(t['low'] is not None and t['duck']<=t['low']<=300 for t in w)>=19,
            'Speaker latency exceeded 300 ms')

def main(folder):
    folder.mkdir(exist_ok=False)
    image=(BASE/'firmware/build-acoustic/miss-minute-agent.bin').read_bytes()
    elf=image[176:180].hex()
    with open_badge() as badge,tempfile.TemporaryDirectory() as tmp:
        boot=ping(badge)
        time.sleep(4)
        require(volume(badge)==80,'Expected saved volume 80')
        results=[]
        for mode,count in [('noise',3),('speech',20)]:
            plan=stimuli(mode,count,Path(tmp),.25,hiss=1350)
            row=run(badge,boot,150+270*count,mode,plan,volume=80,
                    inspect=lambda rows,m:measure(rows,m,plan,mode=='noise'))
            row.update(boot=boot.split()[2].decode(),image=hashlib.sha256(image).hexdigest(),
                       scale=.25,sources=[hashlib.sha256(x.tobytes()).hexdigest() for x,_ in plan.values()])
            (folder/(mode+'.json')).write_text(json.dumps(row,indent=2)+'\n')
            results.append(row)
        require(volume(badge)==80 and ping(badge)==boot,'State changed')
        for r in results:
            check(r,elf)
    print('Gate B external fixture PASS')

if __name__=='__main__':
    main(Path(sys.argv[1]))
