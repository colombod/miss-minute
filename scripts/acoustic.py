"""Instrumented temporary firmware only. No raw microphone samples written to disk."""
import os, argparse, re, subprocess, time, wave, tempfile
from pathlib import Path
import numpy as np
from stop_evidence import reference_stop
from duplex_lab import ping,open_badge,lab,BASE,playback

dtype=np.dtype([('mic','<i2',160),('ref','<u2',2),('flags','<u2'),('ms','<u2'),('wire','u1',244)])
assert dtype.itemsize==572
tapped=np.dtype(dtype.descr[:2]+[('bands','<u2',(2,64))]+dtype.descr[2:])
assert tapped.itemsize==828

def rising(x):
    return np.flatnonzero(x&~np.r_[False,x[:-1]])*20

def correlate(signal,source):
    # Use the known near-end waveform, independent of both voice detectors.
    n=1<<(len(signal)+len(source)).bit_length()
    product=np.fft.rfft(signal,n)*np.fft.rfft(source,n).conj()
    corr=np.abs(np.fft.irfft(product/(abs(product)+1e-8),n)[:len(signal)-len(source)+1])
    i=int(corr.argmax())
    return i/8,float(corr[i]/max(1e-8,np.median(corr)))

def report(rows,scheduled,mode):
    flags=rows['flags']
    ref=rows['ref'].ravel().astype(float)
    mic=rows['mic'].ravel().astype(float)
    duck=rising(flags&2!=0)
    cuts=rising(flags&8!=0)
    print('Duck / cut ms',duck.tolist(),cuts.tolist())
    print('ADC ref mean-absolute p50/p95/max',np.percentile(ref,[50,95,100]).astype(int).tolist(),
          'mic RMS',round(np.std(mic),1),'playing frames',int(np.count_nonzero(flags&4)))
    env=np.abs(mic.reshape(-1,80)).mean(axis=1)
    if np.std(env) and np.std(ref):
        print('Mic / reference envelope correlation',round(float(np.corrcoef(env,ref)[0,1]),3))
    print('VAD frames',int(np.count_nonzero(flags&1)),'peak tick gap ms',int(np.diff(rows['ms']).max()))
    if np.max(ref)<5 or np.std(mic)<5 or np.count_nonzero(flags&4)<.35*len(rows):
        raise RuntimeError('No verified speaker reference or mic response')
    if mode=='noise':
        # Confirm stimulus reached the badge even when it didn't trigger a cut.
        ratios=[]
        for at,x in scheduled:
            start=at*8
            _,conf=correlate(mic[start:start+len(x)//3+8000],x[::3].astype(float))
            ratios.append(round(conf,1))
        print('Noise alignment ratios',ratios)
        if not ratios or min(ratios)<10:raise RuntimeError('Noise could not be independently located')
    if mode not in ('speech','mix-speech'):
        if len(duck) or len(cuts):raise RuntimeError('Unexpected suppression or cut')
        return
    results=[]
    matched=[]
    drive=[]
    verified=0
    vad_count=0
    for at,x in scheduled:
        left=at
        segment=mic[left*8:left*8+len(x)//3+8000]
        if mode=='mix-speech':
            onset,confidence=at,None # exact sample counter, no acoustic alignment
        else:
            onset,confidence=correlate(segment,x[::3].astype(float))
            onset+=left
        t=int(onset//10)
        before=np.median(ref[t-20:t])
        activity=flags[t//2:t//2+60]&1
        vad_count+=int(bool(activity.any()))
        # Ten consecutive low reference bins, confirmed by a received cut.
        d=next((v for v in duck if onset<=v<onset+1200),None)
        c=next((v for v in cuts if onset<=v<onset+1200),None)
        evidence=reference_stop(ref,onset,d,c)
        quiet=evidence['transition']
        print('Onset ms, correlation ratio, pre-speech reference',round(onset),("injected" if confidence is None else round(confidence,1)),round(before),
              'duck, cut, low reference offsets ms',[None if v is None else round(v-onset) for v in (d,c,quiet)])
        valid=(confidence is None or confidence>=10) and before>5
        verified+=int(valid)
        if valid and c is not None and d is not None:
            if quiet is not None:drive.append(round(quiet-onset))
            matched.append(round(c-onset))
        results.append(valid and d is not None and c is not None and quiet is not None and evidence['upper']<300)
    print('Verified overlap windows, VAD windows',verified,vad_count)
    print('Matched, within 300 ms, total',len(matched),sum(results),len(results))
    if matched:print('Confirmed cut p50/p95 ms',np.percentile(matched,[50,95]).round().astype(int).tolist())
    if drive:print('Reference fall p50/p95 ms',np.percentile(drive,[50,95]).round().astype(int).tolist())
    if not results or len(cuts)!=len(results) or sum(results)<.95*len(results):
        raise RuntimeError('Interruption target missed or insufficient evidence')

def stimuli(mode,n,folder,scale=.15,*,hiss=0):
    if mode=='echo':return {}
    overlay=mode.startswith('mix-')
    if not overlay:
        settings=subprocess.check_output(['osascript','-e','get volume settings'],text=True)
        if 'output muted:false' not in settings:raise RuntimeError('Mac is muted')
    plan={}
    rng=np.random.default_rng(42)
    for i in range(n):
        at=3000+i*5400
        if mode in ('speech','mix-speech'):
            x=np.fromfile(lab/('follow.pcm' if i%2 else 'stop.pcm'),'<i2')[:48000]
        else:
            t=np.arange(48000)/24000
            x=(np.sin(2*np.pi*(260+40*np.sin(3*t))*t)*1200+
               rng.standard_normal(len(t))*np.where(t%.19<.006,2700,100)+
               4800*np.exp(-60*(t%.75))*np.sin(900*t)).clip(-16000,16000).astype('<i2')
            if hiss:
                # A known broadband bed enables independent onset alignment
                # even when the tone is masked by the badge speaker.
                freq=np.fft.rfftfreq(len(t),1/24000)
                bed=np.fft.irfft(np.fft.rfft(rng.standard_normal(len(t)))*((freq>=1700)&(freq<=3600)))
                x=(x+bed*hiss/bed.std()).clip(-16000,16000).astype('<i2')
        if overlay:
            # Fixed digital level for the speech clips.
            plan[at]=(np.rint(x.astype(float)/12).astype('<i2') if mode=='mix-speech' else x,None)
            continue
        # Limit the generated file itself, leaving macOS output untouched.
        if not 0<scale<=.35:raise ValueError('Unsafe clip scale')
        x=np.rint(x.astype(float)*scale).astype('<i2')
        path=folder/f'{i}.wav'
        with wave.open(str(path),'wb') as w:
            w.setparams((1,2,24000,0,'NONE',''));w.writeframes(x.tobytes())
        plan[at]=(x,path)
    return plan

def run(w,boot,ticks,mode,plan,profile=3,*,volume=0,source=None,inspect=None,session=None):
    rows=np.empty(ticks,dtype=dtype)
    scheduled=[]
    players=[]
    env={'PATH':os.environ['PATH']}
    if source:
        env.update(GATE_A_SOURCE=str(source[0].resolve()),GATE_A_HASH=source[1])
    host='backend/test/acoustic-host.mjs'
    if session is not None:
        host='backend/test/gate-c-host.mjs'
        env['GATE_C_VOICE']=str(session.folder.resolve())
    proc=subprocess.Popen(['node',host],cwd=BASE,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        if proc.stdout.readline()!=b'READY\n':raise RuntimeError('No classifier')
        w.timeout=4
        overlay=mode.startswith('mix-')
        w.write(b'PROOM '+boot.split()[2]+b' %d %d %d %d\n'%(ticks,profile,overlay,volume))
        if overlay:
            m=re.fullmatch(rb'MMA1 TEST ([0-9a-f]{8})',w.readline().strip())
            clips=np.zeros((2,48000),dtype='<i2')
            for j,(x,_) in enumerate(list(plan.values())[:2]):clips[j,:len(x)]=x
            if not m or not playback(w,m[1],clips.tobytes()):raise RuntimeError('Overlay upload failed')
            print('Injected clip RMS',np.std(clips.astype(float),axis=1).round(1))

        seq=0
        # The next label uses only samples forwarded through this batch.
        # Compute it in the idle part of the 60 ms USB cycle.
        command=0
        slowest=(0.,0)
        checks={}
        for _ in range(ticks//3+90):
            line=w.readline().strip()
            if not line:raise RuntimeError('Badge timeout')
            if line.startswith(b'MMA1 ROOMDATA '):
                received=time.monotonic()
                if int(line.split()[-1])!=seq+3:raise RuntimeError('Out of order')
                packet=w.read(3*rows.dtype.itemsize)
                rows[seq:seq+3]=np.frombuffer(packet,dtype=rows.dtype)
                proc.stdin.write(rows['wire'][seq:seq+3].tobytes())
                if session is not None:
                    proc.stdin.write(bytes([command]))
                proc.stdin.flush()
                reply=proc.stdout.read(732)
                if len(reply)!=732:raise RuntimeError('Local provider closed')
                w.write(reply)
                slowest=max(slowest,((time.monotonic()-received)*1000,seq))
                if session is not None:
                    session.receive(proc.stdout,seq,reply)
                    command=session.command(seq+3)
                seq+=3
                if seq*20 in plan:
                    x,path=plan[seq*20]
                    scheduled.append((seq*20,x))
                    if not overlay:players.append(subprocess.Popen(['afplay',str(path)]))
                if seq%1500==0:print('Seconds',seq//50,flush=True)
            elif line.startswith(b'MMA1 '):
                print(line.decode(),flush=True)
                name=line.split()[1]
                if name in checks:raise RuntimeError('Duplicate telemetry')
                if name==b'ROOMELF':checks[name]=line.split()[2].decode()
                elif name.startswith((b'FD',b'ROOM')):
                    checks[name]=list(map(int,line.split()[2:]))
                if name==b'ROOM' and checks[name]==[ticks,828]:
                    rows=np.empty(ticks,dtype=tapped)
                    checks[name]=[ticks]
                if name==b'ROOMEND':break
        if seq!=ticks or checks[b'ROOMEND'][:2]!=[ticks,1]:raise RuntimeError('Incomplete acquisition')
        if any(p.wait()!=0 for p in players):raise RuntimeError('Mac playback failed')
        if ping(w)!=boot:raise RuntimeError('Boot changed')
        print('Max USB host service ms, start tick',slowest,flush=True)
        if inspect:return inspect(rows,checks)
        report(rows,scheduled,mode)
        if checks[b'FDLOSS']!=[0,0,0] or checks[b'FDAFE'][1] or checks[b'FDCPU']!=[0,0,1]:
            raise RuntimeError('Realtime scheduling failed')
    finally:
        rows.fill(0)
        for player in players:
            if player.poll() is None:player.terminate()
        proc.stdin.close()
        if proc.wait(timeout=5):raise RuntimeError("Acoustic host failed")

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['echo','speech','noise','mix-speech','mix-noise'])
    parser.add_argument('amount',type=int,help='seconds for echo, trial count otherwise')
    parser.add_argument('--profile',type=int,choices=range(4),default=3)
    parser.add_argument('--scale',type=float,default=.15)
    args=parser.parse_args()
    ticks=args.amount*50 if args.mode=='echo' else 150+270*args.amount
    ticks+=(-ticks)%3
    if not 150<=ticks<=15000 or args.amount<1:parser.error('Outside 3–300 s window')
    with tempfile.TemporaryDirectory() as tmp:
        plan=stimuli(args.mode,args.amount,Path(tmp),args.scale)
        with open_badge() as badge:
            boot=ping(badge)
            print(boot,flush=True)
            time.sleep(4)
            run(badge,boot,ticks,args.mode,plan,args.profile)
