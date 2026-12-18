"""One paired inference pass, then independent checks on the saved traces."""
import sys,json,hashlib,ctypes as ct
from pathlib import Path
import numpy as np
sys.path.insert(0,'experiments/temporal-echo')
from run import reference,evaluate,times,load,sha,source
E=Path('contracts/evidence')
D=Path('.private/response-scope')
S=Path('experiments/response-scope')
reports=[E/(n+'.json') for n in ('temporal-echo','temporal-quiet','temporal-device','temporal-forensics')]
old,quiet,call,forensic=map(load,reports)
for doc in (old,quiet,call):
    for p,h in doc['seal'].items():assert sha(p)==h,p
rows=old['rows']
for r in rows:
    for k in ('control','mixed'):
        if k in r:
            a=r[k]
            r[k]=dict(sha=a['sha'],lags=a['lags'],baselineCuts=a['cuts'],mutes=a.get('mutes',[]))
    r.pop('cutsResult',None)
    r.pop('baselineResult',None)
for doc,group,folder in [(quiet,'quiet','temporal-quiet'),(call,'competing','temporal-echo')]:
    for row in doc['rows']:
        r=dict(id=row['id'],source=folder,group=group,onsets=[e['onset'] for e in row['events']])
        for k,m in row['lanes'].items():
            cuts=[10*x for x in m['metrics']['FDCUTS'][1:] if x]
            if group=='competing':
                cuts=next(x['current']['replay'] for x in forensic['rows'] if x['id']==r['id'] and x['lane']==k)
            r[k]=dict(sha=m['sha'],baselineCuts=cuts,mutes=[10*x for x in m['metrics']['FDMUTES'][1:] if x])
        rows.append(r)
tracks=[(r,k) for r in rows for k in ('control','mixed') if k in r]
assert len(tracks)==len(set(r[k]['sha'] for r,k in tracks))==85
for r,k in tracks:assert sha(source(r,k))==r[k]['sha']
lib=D/'compare.dylib'
fn=ct.CDLL(str(lib)).compare
fn.argtypes=[ct.c_void_p]*4;fn.restype=None
files=[*reports,lib,Path('contracts/ResponseScope.lean'),Path('experiments/paired-intent/features.hpp'),*S.glob('*')]
seal={str(p):sha(p) for p in files if p.is_file()}
dest=E/'response-scope.json'
assert not dest.exists()
with (D/'once.lock').open('x') as out:json.dump(seal,out)
def tracefile(r,k):return D/(r['source']+str(r['id'])+k+'.npz')
for r,k in tracks:
    a=r[k]
    pcm=np.fromfile(source(r,k),'<i2')
    assert len(pcm)==384000 and hashlib.sha256(pcm.tobytes()).hexdigest()==a['sha']
    ids=np.zeros(400,'u8')
    if 'lags' in a:
        for i,lag in enumerate(a['lags']):
            t=np.arange(400)*480-lag-4800-86400*i
            ids[(t>=0)&(t<86400)]=i+1
    else:ids[10:190]=1;ids[190:370]=2
    actions=np.zeros(400,'u1');raw=np.zeros((400,10),'f8')
    fn(*(v.ctypes.data for v in [pcm,ids,actions,raw]))
    with tracefile(r,k).open('xb') as f:np.savez(f,ids=ids,actions=actions,raw=raw)
audit=True
for r,k in tracks:
    a=r[k]
    with np.load(tracefile(r,k)) as f:ids,actions,raw=f['ids'],f['actions'],f['raw']
    expected,_=reference(ids,raw[:,:5])
    good=times(raw[:,8]==1)==a['baselineCuts'] and expected==actions.tolist()
    pending=False
    latest=last=count=0
    for id,row in zip(ids.tolist(),raw):
        run,op,wait,current,_,frames=map(int,row[4:])
        reset=id>latest>0 and not last
        pending=pending or bool(id>latest>0 and last)
        latest=max(latest,id)
        release=pending and not run
        if release:pending=False
        count=0 if release else 1 if reset else count+1
        good &= (current==latest and wait==pending and frames==count and
                 op==(2 if release else int(reset)) and run in (0,last+1))
        last=run
    a.update(cuts=times(actions==1),responses=ids[actions==1].tolist(),verified=good,
             resetBefore=times(raw[:,5]==1),releaseAfter=times(raw[:,5]==2),trace=sha(tracefile(r,k)))
    audit &= good
    if k=='mixed':
        r['result']=evaluate(r)
        r['result']['ok'] &= a['responses']==[1,2]
        print(r['group'],r['id'],r['control']['cuts'],a['cuts'],r['result']['ok'],good)
failed=[(r['group'],r['id']) for r in rows if (r['group']!='competing' and r['control']['cuts']) or
        (r['group'] in ('fit','offline','duplex','quiet') and not r['result']['ok'])]
with dest.open('x') as f:json.dump(dict(seal=seal,audit=audit,failed=failed,passed=audit and not failed,rows=rows),f,indent=2,allow_nan=False)
print('audit',audit,'failed',failed)
