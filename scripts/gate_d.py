"""One-way USB instrumentation. Only the badge opens the voice connection."""
import os,sys,json,time,subprocess,secrets,tempfile,urllib.request
from pathlib import Path
import numpy as np
from gate_a import inspect,volume,require
from gate_d_check import verify
from stop_evidence import strict_session
from gate_b import measure
import gate_c as c
import gate_c_noise as noise
from acoustic import open_badge,ping,stimuli,BASE

private=BASE/'.private/gate-d'
image=BASE/'firmware/build-gate-d/miss-minute-agent.bin'
dtype=np.dtype([('mic','<i2',160),('ref','<u2',2),('flags','<u2'),('wire','<u2',(1,)),('ms','<u2'),('played','<u2'),('bands','<u2',(2,17)),('level','<u2')])
def result(run,epoch=0):
    req=urllib.request.Request('https://miss-minute-gate-d.vercel.app/api/fixture?key=result-'+run+'-'+str(epoch),
            headers={'Authorization':'Bearer '+(private/'admin').read_text()})
    for i in range(8):
        try:
            with urllib.request.urlopen(req,timeout=10) as r:return json.load(r)
        except Exception as e:
            if i==7:raise
            time.sleep(2)

def ready(w):
    boot=ping(w)
    for i in range(40):
        w.write(b'PNET\n')
        if b'MMA1 NET 1 1 1' in w.read(4096):break
        time.sleep(2)
    else:raise RuntimeError('No network or time sync')
    from gate_d_delivery import command
    command(w,b'DNET',b'DNET')
    require(volume(w)==80,'Volume changed')
    return boot

def read_trace(w,values):
    import zlib,struct
    size=int(values[0])
    require(0<size<=5400*32 and size%32==0,'Trace length')
    raw=w.read(size)
    require(len(raw)==size and zlib.crc32(raw)==int(values[1],16),'Trace CRC')
    return list(struct.iter_unpack('<6If4B',raw))

def collect(w,boot,run,ticks,gain,plan,trace=None,active_triggers=None,*,timed=False):
    rows=np.empty(ticks,dtype=dtype)
    players=[]
    # Trigger the acoustic disturbance relative to actual badge playout.
    # USB supplies observation only. The scheduled scoring windows stay fixed.
    pending={}
    if run.startswith(('session-','resume-','scoped-')):
        pending={c.STARTS[1]:597+10,c.STARTS[4]:1671+10}
        if run.startswith('session-'):pending[c.KNOCK]=2952+6
    if active_triggers is not None:
        require(run.startswith(('flow-','scoped-','pace-','combo-','recover-')) and not active_triggers,'Invalid active trial')
        # Count cadence is 50 frames. Anchor the first prompt on the
        # preceding word to allow for Mac playback startup (~200 ms).
        pending={c.STARTS[1]:551,c.STARTS[4]:1676}
    if run.startswith('flow-'):
        require(active_triggers is not None,'Missing flow triggers')
        pending={c.STARTS[1]:617,c.STARTS[4]:1691}
    if run.startswith('pace-'):pending={12360:551,33840:1625}
    if run.startswith(('combo-','recover-')):pending={12360:635,33840:1709}
    if timed:
        require(run.startswith('flow-') and ticks==2400,'Unexpected timed test')
        pending={12360:300,33840:1374}
    due={}
    elapsed=None
    w.timeout=22
    w.write(b'PD '+boot.split()[2]+b' %d %d '%(ticks,gain)+run.encode()+b'\n')
    m={};seq=0;rtt=[]
    while True:
        line=w.readline().strip()
        require(line,'Badge timeout')
        if not line.startswith(b'MMA1 '):continue
        k,*values=line.split()[1:]
        if k==b'DDATA':
            require(int(values[0])==seq+3,'Out of order')
            rows[seq:seq+3]=np.frombuffer(w.read(3*dtype.itemsize),dtype=dtype)
            seq+=3
            for at,target in list(pending.items()):
                if timed:
                    # Align with recognition.rank's fixed capture clock. The
                    # sequence identifies the passage, never a delayed launch.
                    if seq*20<at:continue
                    current=int(rows['played'][seq-1])
                    if seq*20!=at or not target<current<=target+450:
                        print('No matching passage at launch',at,current,flush=True)
                        del pending[at]
                        continue
                    active_triggers[at]=dict(anchorMs=at,sequence=current)
                    due[at]=seq
                if at not in due:
                    played=rows['played'][seq-3:seq]
                    if run.startswith(('flow-','pace-','combo-','recover-')) and target not in played:
                        # If a cut skipped this marker, never transfer a prompt
                        # to a later passage. Continue draining USB to restore safely.
                        if max(played)>target:
                            print('Missed passage marker',target,flush=True)
                            del pending[at]
                        continue
                    hits=np.flatnonzero(played>=target)
                    if not len(hits):continue
                    anchor=seq-2+int(hits[0])
                    due[at]=anchor
                    if active_triggers is not None:
                        due[at]+=47 if at==c.STARTS[1] and not run.startswith(('flow-','pace-','combo-','recover-')) else 0
                        active_triggers[at]=dict(anchorMs=anchor*20,sequence=int(rows['played'][anchor-1]))
                if seq>=due[at]:
                    if active_triggers is not None:active_triggers[at]['launchMs']=seq*20
                    print('External trigger',at,seq*20,flush=True)
                    players.append(subprocess.Popen(['afplay',str(plan[at][1])]))
                    del pending[at]
            if run.startswith('resume-') and elapsed is None and np.any(rows['flags'][seq-3:seq]&16):
                elapsed=seq
            if elapsed and not rows['flags'][seq-1]&16:
                elapsed=0
                print('Restart',seq*20,flush=True)
                pending[c.KNOCK]=1097+6
                for at,target in [(c.STARTS[5],2400),(c.STARTS[6],60000)]:
                    plan[seq*20+target]=plan[at]
            held=[c.STARTS[1],c.STARTS[4],c.KNOCK] if run.startswith(('session-','scoped-','flow-','pace-','combo-','recover-')) else []
            if run.startswith('resume-'):held=[c.STARTS[1],c.STARTS[4],c.STARTS[5],c.STARTS[6],c.KNOCK]
            if seq*20 in plan and seq*20 not in held:
                players.append(subprocess.Popen(['afplay',str(plan[seq*20][1])]))
            if seq%1500==0:print('Seconds',seq//50,flush=True)
            continue
        print(line.decode(),flush=True)
        if k==b'DREJECT':raise RuntimeError('Not armed')
        if k==b'STRACE':
            frames=read_trace(w,values)
            if trace is not None:trace.extend(frames)
            m[k]=[len(frames),int(values[1],16)]
        elif k==b'DRTT':
            rtt=np.frombuffer(w.read(int(values[0])*2),dtype='<u2').tolist()
        elif k==b'ROOMELF':m[k]=values[0].decode()
        else:m[k]=list(map(int,values))
        if k==b'DEND':break
    require(all(p.wait()==0 for p in players),'External playback failed')
    require(ping(w)==boot and volume(w)==80,'Boot or volume changed')
    require(seq and m[b'DEND'][1]==int(boot.split()[2],16),'Bad end state')
    m[b'ROOM']=[ticks]
    m[b'ROOMEND']=[seq,m[b'DEND'][0],m[b'DCOUNTS'][1]]
    return rows[:seq],m,rtt

def trial(name,mode,ticks=0):
    path=private/(name+'.json')
    require(not path.exists(),'Output exists')
    binary=image.read_bytes()
    elf=binary[176:180].hex()
    with tempfile.TemporaryDirectory() as folder,open_badge() as w:
        tmp=Path(folder)
        plan={}
        gain=80
        server=mode
        seed=151219
        if mode in ['a65','a72','a80']:
            ticks=15150;gain=int(mode[1:])
        if mode=='challenge':
            ticks=noise.TICKS;server='noise';plan=noise.plan_for(tmp,seed)
        if mode in ['speech','noise','control']:
            n={'speech':20,'noise':3,'control':2}[mode]
            ticks=150+270*n
            if mode=='control':server='speech'
            plan=stimuli(server,n,tmp,.25,hiss=1350)
            if mode=='speech':
                # Budget for 120 provider ticks of quiet, wireless prefill
                # and a full active interval before each fresh interruption.
                ticks=8610
                plan={4200+8400*i:x for i,x in enumerate(plan.values())}
            if mode=='control':
                # Gate A's specified re-arm control uses the follow-up twice.
                # Here it is played acoustically instead of ADC injection.
                plan[3000]=plan[8400]
        if mode in ['session','resume']:
            s=c.Session(BASE/'.private/gate-c-voice',tmp)
            ticks=c.TICKS;plan=s.plan
        if not ticks:ticks=900
        run=server+'-'+secrets.token_hex(4)
        boot=ready(w)
        print(run,boot,ticks,flush=True)
        rows,m,rtt=collect(w,boot,run,ticks,gain,plan)
        if mode in ['speech','noise','control']:
            r=measure(rows,m,plan,mode=='noise',noise_locator=noise.locate)
            r.update(scale=.25,sources=[c.sha(x.tobytes()) for x,_ in plan.values()])
        elif mode=='challenge':r=noise.measure(rows,m,plan)
        elif mode in ['session','resume']:
            data=result(run)
            require(data['run']==run and data['epoch']==0,'Unknown server run')
            if mode=='resume':
                other=result(run,1)
                require(other['run']==run and other['epoch']==1,'Unexpected link')
                restart=int(np.flatnonzero(rows['flags']&16)[-1])+1
                # Shift the second link to its actual device clock. A new
                # link has its own receipt sequence and provider generations.
                data['events']+=[[t+restart,k,v] for t,k,v in other['events']]
                data['flags']+=[0]*(restart-len(data['flags']))+other['flags']
                data['recognized']+=other['recognized']
                data['duplicates']+=other['duplicates']
                data['late']+=other['late']
                s.onsets=[*c.STARTS[:5],restart*20+2400,restart*20+60000,restart*20+22320]
            s.events=data['events'];s.recognized=data['recognized'];s.flags=data['flags']
            s.duplicates=data['duplicates'];s.late=data['late']
            r=s.finish(rows,m)
            r['region']=data['region']
            if mode=='resume':r['restored']=other['restored']
            r['manifest']=c.sha((s.folder/'manifest.json').read_bytes())
        else:r=inspect(rows,m)
        if mode in ('speech','control'):
            for wdw in r['windows']:
                start=int(wdw['onset']//20)
                span=rows[start:start+65]
                wdw['afe_100ms']=[int(np.mean(x)) for x in span['level'].reshape(-1,5)]
                wdw['vad_100ms']=[int(sum(x&1)) for x in span['flags'].reshape(-1,5)]
                wdw['bands_early']=[list(map(int,[*t['bands'][0,:3],*t['bands'][1,:3],t['flags']])) for t in span[:14]]
        repairing=rows['flags']&16!=0
        if repairing.any():
            r['postRepairPlayed']=int(np.count_nonzero(rows['played'][np.flatnonzero(repairing)[-1]+1:]))
            r['duringRepairPlayed']=int(np.count_nonzero(rows['played'][repairing]))
        # On each link, a selected source sequence must strictly increase.
        selected=rows['played'].astype(int)
        indices=np.flatnonzero(selected)
        regressed=[int(j) for i,j in zip(indices,indices[1:]) if selected[j]<=selected[i] and not repairing[i:j].any()]
        r['replayed']=regressed
        r['rttGroups']=[max(rtt[i:i+50]) for i in range(0,len(rtt),50)]
        timing=[int(np.percentile(rtt,q,method='higher')) for q in (50,95,99,100)] if rtt else []
        r.update(run=run,mode=mode,seed=seed,boot=boot.split()[2].decode(),volume=gain,image=c.sha(binary),
                 rtt=timing,batches=len(rtt),recoveryFrames=int(np.count_nonzero(rows['flags']&16)),
                 deployment=os.environ.get('D_REVISION'),source=None)
        if mode.startswith('a'):
            r['source']=next(t for t in json.loads((BASE/'.private/gate-a-12/manifest.json').read_text()) if t['volume']==gain)
        with path.open('x') as out:json.dump(r,out,indent=2)
        print('RTT',timing,len(rtt),'ducks',r['ducks'][:8],'cuts',r['cuts'][:8],flush=True)
        require(image.read_bytes()==binary and m[b'ROOMELF']==elf,'Image mismatch')
        verify(r,elf)
        require(strict_session(r),"Unverified or late reference transition")
        print('PASS',name)
if __name__=='__main__':trial(*sys.argv[1:3],*map(int,sys.argv[3:]))
