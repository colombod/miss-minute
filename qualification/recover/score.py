import sys,os,json,tempfile,hashlib
from pathlib import Path
sys.path.insert(1,'scripts')
import gate_d as g
import scoped_wifi_trial as w
import numpy as np
B=Path(__file__).parent
from passage import assess
load=lambda f:json.loads((B/f).read_text())
d=load('metrics.json')
m=d['metrics']
trace=load('trace.json')
rows=np.load(B/'rows.npz')['rows']
server=load('server.json')
assert server['run']==d['run'] and server['epoch']==0
events=server['events']
faults=[t for t,k,v in events if k=='fault']
recoveries=[(t,v) for t,k,v in events if k=='resumeAudio']
shift=0
if len(faults)==len(recoveries)==1:
    shift=recoveries[0][0]-faults[0]+recoveries[0][1]
# Preserve raw provider event times. Verify delayed words against actual
# wire receipts and measured reference, never against transcript alone.
offers=[(t+shift if k=='word' and v.isdigit() and int(v)>=45 else t,k,v) for t,k,v in events]
with tempfile.TemporaryDirectory() as tmp:
 s=g.c.Session(Path('.private/gate-c-voice'),Path(tmp),physical=False)
 plan={t:s.plan[t] for t in (2400,12360,23880,33840)}
 plan[42000]=s.plan[g.c.STARTS[5]]
 # Locate each question using actual launch clock. No onset credited for a skipped launch.
 prompts=[]
 for at,(clip,_) in plan.items():
    scheduled=at in (12360,33840)
    trig=d['triggers'].get(str(at))
    if scheduled and not trig:continue
    launch=trig['launchMs'] if trig else at
    if launch>=20*m['DCOUNTS'][0]:continue
    onset,confidence=w.correlate(rows['mic'].ravel().astype(float)[launch*8:launch*8+len(clip)//3+8000],clip[::3].astype(float))
    onset+=launch
    p=dict(at=at,launch=launch,onset=onset,confidence=confidence)
    if scheduled:
        j=int(onset//10)
        ref=rows['ref'].ravel().astype(float)
        mute=next((x for x in m['MUTES'] if onset<=x<onset+1200),None)
        cuts=w.rising(rows['flags']&8!=0).tolist()
        cut=next((x for x in cuts if onset<=x<onset+1200),None)
        p.update(mute=mute,cut=cut,stop=w.reference_stop(ref,onset,mute,cut),origin=(j-20)*10,drive=ref[j-20:j+140].tolist())
    prompts.append(p)
 words=w.responses(rows,s,offers)
votes=[dict(at=r[0],finished=r[1],reply=r[2],sequence=r[3]) for r in trace if r[7]==1]
print('votes',votes,'mutes',m['MUTES'])
print('prompts',[{k:v for k,v in x.items() if k!='drive'} for x in prompts])
audible=[x for x in words if x['credited']]
print('audible',[(x['key'],round(x['ratio'],2)) for x in audible])
print('partial',[x for x in audible if x['ratio']<.9 or x['reference']<.65])
def values(k):return [v for _,name,v in events if name==k]
windows=[p for p in prompts if 'stop' in p]
boundaries=[]
for t,kind,value in events:
    if kind!='cut' or t in faults:continue
    left=[int(x['key']) for x in audible if x['key'].isdigit() and x['start']<t]
    right=[int(x['key']) for x in audible if x['key'].isdigit() and x['start']>t]
    if left and right:boundaries.append([left[-1],right[0]])
checks=dict(recovery=len(faults)==len(recoveries)==1 and recoveries[0][0]-faults[0]==40 and faults[0] in [t for t,k,_ in events if k=='cut'] and values('epoch')==[0,1,2] and len(values('request'))==2 and len(values('start'))==6 and m['GAPS']==[0,0,3],
noRejectedResume=not values('rejected-resume'),sustained=assess(dict(prompts=prompts),rows,trace,events,B),
expected=boundaries==[[6,7],[12,13]] and values('passage')==[345,694],
health=m['DEND'][0]==1 and m['FDLOSS']==[0,0,0] and m['FDSCOPE'][1]==0 and m['FDAFE'][1]==0 and m['ROOMCLIP']==[0,0,0] and m['ROOMVOL']==[80,80] and min(m['STACKS'])>=1024,
trace=len(trace)==5400 and all(r[0]==20*(i+1) and r[1]>=r[0] for i,r in enumerate(trace)),
prompts=len(prompts)==5 and all(p['confidence']>=10 for p in prompts) and values('input')==[1,2,4,5,6],
stops=len(windows)==2 and all(p['stop']['status']=='observed' and 0<=p['stop']['upper']<300 for p in windows),
ownership=[x['reply'] for x in votes]==[1,3] and len(windows)==2 and all(x['sequence'] and p['mute'] and p['onset']<=x['at']<=x['finished']<=p['mute'] for x,p in zip(votes,windows)),
cuts=server['cut']==len(values('cut'))==3 and m['FDSCOPE'][2]==sum(bool(x) for x in m['MUTES'])==2 and m['DCOUNTS']==[5400,3,0],
count=[int(x['key']) for x in audible if x['key'].isdigit()]==list(range(1,51)),
resumes=len(boundaries)==2 and all(i+1==j for i,j in boundaries) and values('checkpoint')==[j for i,j in boundaries],
answers=[x['key'] for x in audible if not x['key'].isdigit()]==['reply2','reply5'],
complete=len(audible)==52 and all(x['ratio']>=.9 and x['reference']>=.65 and x['credited']>=7 for x in audible))
print(checks,boundaries,values('checkpoint'))
d.update(recognized=server['recognized'],serverTicks=server['tick'],deployment=(B/'deployment.txt').read_text().strip(),image=hashlib.sha256(Path('.private/pace/sim/build-gate-d/miss-minute-agent.bin').read_bytes()).hexdigest(),prompts=prompts,votes=votes,words=words,events=events,checks=checks,boundaries=boundaries,passed=all(checks.values()),vetoes=sum((r[10]&7)==5 for r in trace))
for key in ('DSTART','DEND'):m[key]=m[key][:1]
(B/'recover-wifi.json').write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
