"""One fixed evaluation, in the workspace root. Findings are never used as inputs."""
import ast,json,sys,time,datetime
from pathlib import Path
import numpy as np
from scipy.signal import firwin,upfirdn
from signal_io import D,R,load,pair,mix,levels,p90,sha
from stream import Separator,factory,replay,SILERO
BASE=Path('experiments/neural-overlap')
E=Path('contracts/evidence')
def timestamp():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def measure(worker,model,m,r,report):
    a,b,costs=replay(worker,model,m,r)
    report.extend(costs)
    return dict(raw=b,neural=a)
def pure(g):
    return dict(events=g.events,activeMs=len(g.active)*32)
def native(g,r):
    # The corpus has two repetitions separated by a near-only interval.
    # Inspect only sustained evidence strictly inside continuous playback.
    levels32=levels(r,512)
    thresh=.1*p90(levels32)
    segments=[]
    for lo,hi in [(0,len(levels32)//3),(len(levels32)*2//3,len(levels32))]:
        active=set(g.active)
        at=[(i+1)*32 for i in range(lo+2,hi) if min(levels32[i-2:i+1])>thresh]
        hits=[t for t in at if t in active]
        segments.append(dict(eligibleMs=len(at)*32,detectedMs=len(hits)*32,first=hits[0] if hits else None))
    return dict(segments=segments,events=g.events)
def timed(g,control,starts):
    events=[]
    for onset in starts:
        candidates=[t-onset for t in g.events if onset<=t<onset+2000]
        conflict=any(onset-300<=t<onset+300 for t in control.active)
        early=any(onset-300<=t<onset for t in g.active)
        d=next(iter(candidates),None)
        events.append(dict(onset=onset,delay=d,controlActive=conflict,early=early,
            cleanHit=d is not None and d<300 and not conflict and not early))
    extra=[t for t in g.events if not any(k<=t<k+2000 for k in starts)]
    return dict(events=events,extra=extra,allTriggers=g.events,
                sessionOK=all(e['cleanHit'] for e in events) and not extra and not control.events)
def legacy():
    lab=Path('.private/eve-audio')
    def read(name):return np.fromfile(lab/(name+'.pcm'),dtype='<i2').astype(float)
    tree=ast.parse(Path('scripts/duplex_lab.py').read_text())
    tree.body=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='stimulus']
    ns=dict(read=read,np=np)
    exec(compile(tree,'mixer','exec'),ns)
    audit=json.loads((E/'overlap-audit.json').read_text())
    def down(x):
        return upfirdn(2*firwin(61,.30),x/32768,up=2,down=3)[:160000].astype('f')
    for case in ('echo','echo-room','echo-fan','echo-late','noise'):
        control,ref=ns['stimulus'](case).T.astype(float)
        yield case,down(control),down(ref),None
        if case=='noise':continue
        for label in ('sweep','count'):
            if label=='count':
                x=np.rint(read('badge-bench-count')[2200*24:12200*24]*.35)
                ns['read']=lambda name:np.pad(x,(29*24000,0))
                control,ref=ns['stimulus'](case).T.astype(float)
                ns['read']=read
            starts=audit['sources'][label]['times']
            y=control.copy()
            for at,k in zip(starts,['stop','follow']):
                voice=np.rint(read(k)/12)
                y[at*24:at*24+len(voice)]+=voice
            assert np.max(abs(y))<32767
            yield label+'-'+case,down(y),down(ref),(down(control),starts)
    voice=np.fromfile('.private/gate-c-voice/ask4.pcm',dtype='<i2')/11.
    y=np.zeros(240000)
    y[48000:48000+len(voice)]=voice
    yield 'unintended',down(y),down(y*0),None
def main():
    reportpath=E/'neural-overlap.json'
    items=json.loads((D/'manifest.json').read_text())
    assert len(items)==32 and sum('sites' in x for x in items)==15
    for item in items:
        for nm,digest in item['files'].items():assert sha(R/nm)==digest
    files=[*sorted(BASE.glob('*.py')),BASE/'contract.md',BASE/'worker.sh',BASE/'DuplexAec.java',
           D/'DuplexAec.class',D/'DuplexAec$Part.class',D/'manifest.json',D/'model1.tflite',D/'model2.tflite',
           SILERO,Path('backend/lib/voice-policy.mjs'),Path('scripts/duplex_lab.py'),E/'overlap-audit.json',
           *[Path('.private/eve-audio')/(k+'.pcm') for k in ['badge-bench-count','sweep','stop','follow']],
           Path('.private/gate-c-voice/ask4.pcm'),*sorted(D.glob('*.jar'))]
    report=dict(start=timestamp(),hashes={str(p):sha(p) for p in files},records=[],legacy={},complete=False,passed=False)
    assert not reportpath.exists()
    with (D/'scored').open('x') as stamp:json.dump(report,stamp)
    costs=[]
    model=factory()
    with Separator() as worker,(D/'progress.jsonl').open('x') as log:
        for item in items:
            idx=item['id']
            m,r=pair(idx,'far')
            scale=item.get('pairScale',1.)
            control=measure(worker,model,scale*m,scale*r,costs)
            both,play=pair(idx,'double')
            d=measure(worker,model,both,play,costs)
            result=dict(id=idx,controlSeconds=len(m)/16000,doubleSeconds=len(both)/16000,
                        paths={k:dict(far=pure(control[k]),double=native(d[k],play)) for k in d})
            if 'sites' in item:
                near=load(R/f'{idx}-near-mic.wav')[item['anchor']:]
                starts=[a['sample']//16 for a in item['sites']]
                for level in (0,-10):
                    y=mix(m,near,item['sites'],level)
                    assert max(abs(y))*scale<=1
                    h=measure(worker,model,scale*y,scale*r,costs)
                    for key in h:result['paths'][key][str(level)]=timed(h[key],control[key],starts)
            report['records'].append(result)
            print(json.dumps(result),file=log,flush=True)
            print('record',idx+1,'of',len(items),flush=True)
        for name,y,r,extra in legacy():
            d=measure(worker,model,y,r,costs)
            if extra:
                x,starts=extra
                control=measure(worker,model,x,r,costs)
                report['legacy'][name]={k:dict(test=timed(d[k],control[k],starts),control=pure(control[k])) for k in d}
            else:report['legacy'][name]={k:pure(d[k]) for k in d}
    report['end']=timestamp()
    report['cpuMs']={str(q):float(np.percentile(costs,q)) for q in (50,95,99,100)}
    report['blocks']=len(costs)
    report['over32']=sum(1 for v in costs if v>=32)
    report['complete']=True
    report['passed']=all(not x['paths']['neural']['far']['events'] and
        all(seg['detectedMs']>0 for seg in x['paths']['neural']['double']['segments']) and
        ('0' not in x['paths']['neural'] or x['paths']['neural']['0']['sessionOK']) for x in report['records']) and all(
        (v['neural']['test']['sessionOK'] if 'test' in v['neural'] else not v['neural']['events'])
        for k,v in report['legacy'].items() if k!='unintended') and not report['over32']
    with reportpath.open('x') as out:json.dump(report,out,indent=2);out.write('\n')
    print('passed',report['passed'],flush=True)
if __name__=='__main__':main()
