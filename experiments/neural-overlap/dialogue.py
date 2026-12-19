"""One causal simulation with the same closed vocabulary as Gate C."""
from collections import defaultdict,deque
from contextlib import ExitStack
from pathlib import Path
import json, os, struct, subprocess, sys
import numpy as np
from capture import ENCODER,Front,encode,process
from signal_io import D,sha
sys.path.insert(0,'scripts')
from acoustic import correlate
V=Path('.private/gate-c-voice')
E=Path('contracts/evidence/neural-dialogue.json')
SRC=Path(__file__).parent
N=6060

def match(history,templates):
    if not history:return 0,0.
    signal=np.concatenate(list(history)).reshape(-1,3).mean(axis=1)
    scores=[correlate(signal,t)[1] if len(signal)>len(t) else 0 for t in templates]
    score=max(scores)
    return (int(np.argmax(scores))+1 if score>=10 else 0),float(score)

def exchange(host,encoder,channels,receipt,prompt):
    encoder.stdin.write(channels.tobytes());encoder.stdin.flush()
    b=encoder.stdout.read(1284)
    if len(b)!=1284:raise RuntimeError('capture closed')
    host.stdin.write(b+struct.pack('<iB',receipt,prompt));host.stdin.flush()
    size=host.stdout.read(4)
    if len(size)!=4:raise RuntimeError('host closed')
    meta=json.loads(host.stdout.read(int.from_bytes(size,'little')))
    audio=np.frombuffer(host.stdout.read(960),'<i2')
    incoming=np.frombuffer(host.stdout.read(960*meta['n']),'<i2').reshape(-1,480)
    return meta,audio,incoming

def run(host,encoder,clips):
    templates=[x[:len(x)//3*3].astype(float).reshape(-1,3).mean(axis=1) for x in clips]
    history=deque(maxlen=180)
    ref=np.zeros(480*N,'<i2')
    near=np.zeros_like(ref)
    background=np.zeros_like(ref)
    scheduled={120:1}
    recognize={}
    starts=[];matches=[];events=[];cuts=[];decisions=[]
    received=defaultdict(list)
    pending={}
    queue={}
    receipt=-1
    generation=0
    epoch=0
    impact=None
    skipped=0
    channels=np.zeros((480,4),'<i2')
    lastSpeech=0
    for tick in range(N):
        if tick-lastSpeech>=2999:break
        offset=tick*480
        if tick in pending:
            info,pcm=pending.pop(tick)
            if info['flags']&8:
                assert info['epoch']>generation
                generation=info['epoch']
                dropped=[v[0]['tag'] for v in queue.values() if v[0]['flags']&1]
                cuts.append(dict(applied=tick*20,epoch=generation,dropped=dropped))
                queue.clear()
            if info['epoch']==generation:
                queue[info['seq']+12]=(info,pcm)
            else:skipped+=1
        next_receipt=-1
        if tick in queue:
            info,pcm=queue.pop(tick)
            assert info['epoch']==generation
            if info['flags']&1:
                key=info['tag']
                next_receipt=info['seq']
                ref[offset:offset+480]=pcm
                if max(abs(pcm.astype(float)))>65:
                    received[key].append(tick)
                    if len(received[key])==4:
                        if key in ['7','14']:scheduled[tick]=2 if key=='7' else 5
                        if key in ['reply2','reply3','reply5','50']:
                            scheduled[tick+100]={'reply2':3,'reply3':4,'reply5':6,'50':7}[key]
                        if key=='23':
                            impact=tick*20
                            background[offset:offset+120]=np.rint(5000*np.exp(-np.arange(120)/20)*np.cos(np.arange(120)*.6))
        if tick in scheduled:
            k=scheduled[tick]
            sample=clips[k-1]
            near[offset:offset+len(sample)]=sample[:len(near)-offset]
            starts.append(dict(prompt=k,at=tick*20,voiced=bool(np.max(np.abs(ref[offset:offset+480]))>65)))
            recognize[tick+177]=k
        prompt=0
        if tick in recognize:
            prompt,confidence=match(history,templates)
            matches.append(dict(target=recognize[tick],result=prompt,confidence=confidence,epoch=epoch))
        sl=slice(offset,offset+480)
        for delay,g in [(120,.8),(408,.3),(1152,-.15)]:
            j=max(offset,delay)
            if j<offset+480:
                background[j:offset+480]+=np.rint(ref[j-delay:offset+480-delay]*g).astype('<i2')
        channels[:,0]=ref[sl]
        channels[:,1]=channels[:,3]=background[sl]+near[sl]
        meta,pcm,incoming=exchange(host,encoder,channels,receipt,prompt)
        if meta['seq']!=tick:raise RuntimeError('sequence mismatch')
        if meta['flags']&9 or prompt:lastSpeech=tick
        if meta['decision']:decisions.append((tick+1)*20)
        if meta['epoch']!=epoch:
            epoch=meta['epoch'];history.clear()
        history.extend(incoming)
        events.extend(meta['events'])
        # Frame ends at tick+1. A fixed additional four frames for the round trip.
        pending[tick+5]=(meta,pcm)
        receipt=next_receipt
    shadow=np.zeros((len(ref),4),'<i2')
    shadow[:,0]=ref
    shadow[:,1]=shadow[:,3]=background
    return dict(frames=meta['seq']+1,events=events,decisions=decisions,starts=starts,recognized=matches,impact=impact,cuts=cuts,
                voicedPackets=dict(received),lateProviderFrames=meta['stale'],discarded=skipped),shadow[:(meta['seq']+1)*480],ref

def main():
    manifest=json.loads((V/'manifest.json').read_text())
    for k,item in manifest.items():assert sha(V/(k+'.pcm'))==item['sha']
    clips=[np.fromfile(V/f'ask{k}.pcm','<i2') for k in range(1,8)]
    env={k:os.environ[k] for k in ['PATH','HOME','PYTHONPATH','FRONT_PYTHON'] if k in os.environ}
    assert not E.exists()
    with ExitStack() as stack:
        def spawn(*args):
            return stack.enter_context(subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,env=env))
        encoder=spawn(ENCODER,'--pipe')
        host=spawn('node',SRC/'dialogue.mjs')
        assert host.stdout.readline()==b'READY\n'
        with (D/'dialogue-start').open('x') as out:out.write(sha(SRC/'dialogue.md'))
        report,shadow,ref=run(host,encoder,clips)
        for p in (host,encoder):
            p.stdin.close()
            assert p.wait(timeout=10)==0
    engine=Front()
    try:report['controlEvents'],_=process(engine,encode(shadow.tobytes()))
    finally:engine.close()
    report['hashes']={str(path):sha(path) for path in [SRC/k for k in ('dialogue.py','dialogue.md','dialogue.mjs','session.mjs','adapter.mjs')]+[V/'manifest.json',Path('backend/lib/live.mjs'),Path('backend/lib/count-progress.mjs')]}
    report['render']=[k for k in report['voicedPackets']]
    for s in report['starts']:
        if s['prompt'] not in (2,5):continue
        cut=next((x for x in report['cuts'] if s['at']<=x['applied']<s['at']+2000),None)
        if cut:
            s['flushDelay']=cut['applied']-s['at']
            k=cut['applied']*24
            s['activeAtFlush']=bool(np.max(np.abs(ref[k-480:k]))>65)
    with E.open('x') as out:json.dump(report,out,indent=2);out.write('\n')
    print({k:report[k] for k in ('starts','recognized','controlEvents','render','cuts')})
if __name__=='__main__':main()
