"""One real Wi-Fi exchange against the authenticated simulation. Retain metrics only."""
import os,subprocess,secrets,tempfile,json,time
from pathlib import Path
import numpy as np
from gate_d import collect,ready,result,open_badge,c,require
from acoustic import correlate,rising
from stop_evidence import reference_stop
os.umask(0o077)
D=Path('.private/pause-wifi')
E=Path('contracts/evidence')
previous_image=D/'pause-sim/build-gate-d/miss-minute-agent.bin'
def audio():
    route=subprocess.check_output(['system_profiler','SPAudioDataType'],text=True,timeout=15)
    at=route.index('Default Output Device: Yes')
    assert 'MacBook Pro Speakers:' in route[max(0,at-140):at]
    settings=subprocess.check_output(['osascript','-e','get volume settings'],text=True)
    assert 'output volume:88,' in settings and 'output muted:false' in settings

def measure(rows,m,plan,search=8000):
    ref=rows['ref'].ravel().astype(float)
    mic=rows['mic'].ravel().astype(float)
    cuts=rising(rows['flags']&8!=0).tolist()
    mutes=[t for t in m[b'MUTES'] if t]
    heard=[]
    for at,(clip,_) in sorted(plan.items()):
        offset,confidence=correlate(mic[at*8:at*8+len(clip)//3+search],clip[::3].astype(float))
        onset=at+offset
        e=dict(at=at,onset=onset,confidence=confidence)
        if at in (12360,33840):
            mute=next((x for x in mutes if onset<=x<onset+1200),None)
            cut=next((x for x in cuts if onset<=x<onset+1200),None)
            e.update(mute=mute,cut=cut,localMs=None if not mute else mute-onset,
                     ackMs=None if not cut else cut-onset,
                     stop=reference_stop(ref,onset,mute,cut))
        heard.append(e)
    return dict(prompts=heard,mutes=mutes,cuts=cuts)

def responses(rows,session,events):
    # Each credited age maps a completed DAC write to a downlink frame.
    receipt={j-int(x):j for j,x in enumerate(rows['wire'][:,0]) if 0<x<255}
    ref=rows['ref'].ravel().astype(float)
    words=[]
    for start,kind,key in events:
        if kind!='word':continue
        clip=session.clips[key]
        x=np.pad(clip,(0,(-len(clip))%480))
        voiced=np.flatnonzero(np.max(abs(x.reshape(-1,480)),axis=1)>65)+start+3
        credited=[int(t) for t in voiced if t in receipt]
        env=abs(x.reshape(-1,240)).mean(axis=1)
        alignment=0.
        if credited:
            j=2*(receipt[credited[0]]-(credited[0]-start-3))
            for i in range(max(j-10,0),j+18):
                actual=ref[i:i+len(env)]
                if len(actual)==len(env):
                    alignment=max(alignment,float(np.dot(env,actual)/max(1,np.linalg.norm(env)*np.linalg.norm(actual))))
        words.append(dict(key=key,start=start,credited=len(credited),ratio=len(credited)/len(voiced),reference=round(alignment,4)))
    return words

def summarize(trace,m,report,rows):
    # Sequence zero means no offered audio. Electrical silence is measured
    # independently, since an offered block can itself contain silence.
    votes=[]
    for i,r in enumerate(trace):
        if r[7]!=1:continue
        votes.append(dict(capture=r[0],finished=r[1],reply=r[2],sequence=r[3],
                          run=r[4],similarity=r[5],score=r[6],route=r[8]))
    for prompt in report['prompts']:
        if 'stop' not in prompt:continue
        start=prompt['onset']
        prompt['window']=[list(r[:6])+[round(r[6],5)]+list(r[7:10])
                          for r in trace if start-100<=r[0]<=start+min(1200,(prompt['localMs'] or 1100)+100)]
        j=int(start//10)
        prompt['driveStartMs']=(j-10)*10
        prompt['drive']=rows['ref'].ravel()[j-10:j+120].tolist()
    return dict(columns='capturedMs finishedMs reply sequence run similarityQ16 score decision route reset',
        complete=len(trace)==2400 and all(r[0]==20*(i+1) and r[1]>=r[0] and 0<=r[6]<=1
                                          for i,r in enumerate(trace)),
        votes=votes,heldFrames=sum(bool(r[2]) and not r[3] for r in trace),
        maxLagMs=max((r[1]-r[0] for r in trace),default=None),
        requests=m.get(b'REQUESTS',[]))

def main(active=False,flow=False,history=False,timed=False):
    if history:flow=True
    if flow:active=True
    folder=Path('.private/active-wifi') if active else D
    evidence=E/('wifi-active.json' if active else 'wifi-pauses.json')
    if flow:
        folder=Path('.private/flow-wifi')
        evidence=E/'wifi-flow.json'
    image=previous_image
    if history:
        folder=Path('.private/history-wifi')
        evidence=E/'wifi-history.json'
        image=folder/'history-sim/build-gate-d/miss-minute-agent.bin'
    if timed:
        assert history
        folder=Path('.private/timed-wifi')
        evidence=E/'wifi-timed.json'
    triggers={} if active else None
    audio()
    trace=[]
    assert not evidence.exists()
    run=('flow-' if flow else 'scoped-')+secrets.token_hex(4)
    with tempfile.TemporaryDirectory() as tmp,open_badge() as w:
        session=c.Session(Path('.private/gate-c-voice'),Path(tmp),physical=False)
        plan={t:session.plan[t] for t in (2400,12360,23880,33840)}
        plan[40500]=session.plan[18000]
        boot=ready(w)
        with (folder/'series.started').open('x') as out:out.write(run)
        print('Wi-Fi ready',run,flush=True)
        rows,m,rtt=collect(w,boot,run,2400,80,plan,trace,triggers,timed=timed)
    # Store only derived telemetry, without mic audio or credentials.
    traceFile=folder/'trace.json'
    traceFile.write_text(json.dumps(trace,allow_nan=False))
    report=measure(rows,m,plan,11200 if flow else 8000)
    if active:
        report['triggers']=triggers
        for e in report['prompts']:
            if 'stop' in e:
                j=int(e['onset']//10)
                e['preDrive']=rows['ref'].ravel()[j-20:j].tolist()
    report['trace']=summarize(trace,m,report,rows)
    if history:
        report['history']=dict(
            decisions=[dict(capture=r[0],finished=r[1],reply=r[2],sequence=r[3],
                            code=r[10]&7,novel=bool(r[10]&8),searched=bool(r[10]&16))
                       for r in trace if r[10]],
            codes=['none','accepted','tracking','harmonic','transient'])
    report['trace']['sha256']=c.sha(traceFile.read_bytes())
    report.update(run=run,telemetry={k.decode():v for k,v in m.items()},
                  rtt=np.percentile(rtt,[50,95,99,100]).tolist() if rtt else [],
                  deployment='dpl_EwyWMz6KrYoATRXwMgzHriYJyxRj' if flow else 'dpl_HAGQ36TNJjdrp3T8PwSJWaRcMEsD',image=c.sha(image.read_bytes()))
    (folder/'metrics.json').write_text(json.dumps(report,indent=2))
    print(report['prompts'],flush=True)
    data=result(run)
    assert data['run']==run and data['epoch']==0
    words=responses(rows,session,data['events'])
    answers=[a for a in words if a['key'].startswith('reply')]
    events=data['events']
    inputs=[v for _,k,v in events if k=='input']
    assert m[b'ROOMELF']==image.read_bytes()[176:180].hex()
    checks=dict(stack=m[b'FDMEM'][2]>=4096 and min(m[b'STACKS'])>=1024,
        trace=report['trace']['complete'] and len(report['trace']['votes'])==2,
        local=all(x['localMs'] is not None and 0<=x['localMs']<300 for x in report['prompts'] if 'stop' in x),
        health=m[b'DEND'][0]==1 and m[b'FDLOSS']==[0,0,0] and m[b'ROOMCLIP']==[0,0,0] and
        m[b'FDSCOPE'][1]==0 and m[b'FDSCOPE'][0]>=2399 and m[b'FDAFE'][1]==0 and m[b'DCOUNTS']==[2400,2,0],
        prompts=inputs==[1,2,4,5,3] and all(x['confidence']>=10 for x in report['prompts']),
        cuts=len(report['cuts'])==len(report['mutes'])==m[b'FDSCOPE'][2]==data['cut']==2 and
            all(x['mute'] and x['cut'] for x in report['prompts'] if 'stop' in x),
        latency=all(x['stop']['status']=='observed' and x['stop']['upper']<300 for x in report['prompts'] if 'stop' in x),
        answers=[a['key'] for a in answers]==['reply2','reply5','reply3'] and
            all(a['ratio']>=.9 and a['reference']>=.65 for a in answers))
    if active:
        checks['overlap']=len(triggers)==2 and len(report['trace']['votes'])==2 and all(
            v['reply'] and v['sequence'] for v in report['trace']['votes'])
    if flow:
        from flow_measure import assess
        checks['passages']=assess(report,rows,trace,events,folder)
    if history:
        votes=report['trace']['votes']
        windows=[p for p in report['prompts'] if 'stop' in p]
        schedule=([triggers.get(t,{}).get('launchMs') for t in (12360,33840)]==[12360,33840]
                  and all(start<triggers[t]['sequence']<=start+450
                          for t,start in ((12360,300),(33840,1374)))) if timed else (
                      [triggers.get(t,{}).get('sequence') for t in (12360,33840)]==[617,1691])
        checks['ownership']=([v['reply'] for v in votes]==[1,3] and
            schedule and
            all(p['mute'] and p['onset']<=v['capture']<=v['finished']<=p['mute']
                for p,v in zip(windows,votes)))
        checks['history']=(all((r[10]&7==1)==(r[7]==1) for r in trace) and
                           all(k in m and len(m[k])==3 for k in (b'HISTCPU',b'HISTTIME',b'HISTMEM')))
    if timed:
        checks['timing']=schedule and all(p['at']<=p['onset']<=p['at']+1400 and
            p['onset']+len(plan[p['at']][0])/24<=p['at']+3540 for p in windows)
    report.update(events=events,region=data['region'],recognized=data['recognized'],duplicates=data['duplicates'],
        late=data['late'],words=words,checks=checks,passed=all(checks.values()))
    with evidence.open('x') as out:json.dump(report,out,indent=2,allow_nan=False)
    print(checks,answers,flush=True)
if __name__=='__main__':main()
