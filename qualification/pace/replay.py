"""From the original private workspace pass the checkpoint checkout as argv[1]."""
import sys,json,hashlib,subprocess,ctypes as ct
from pathlib import Path
import numpy as np
from collections import Counter
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
D=Path('.private/pace')
project=Path(sys.argv[1])
root=project/'firmware/main'
old=Path('.private/history-wifi/history-wifi/main')
for n in ('paired-intent/detector.hpp','paired-intent/weights.hpp','paired-intent/features.hpp','turn-guard/temporal.hpp','turn-guard/guard.hpp','turn-guard/stream.cpp','turn-guard/scope.hpp','residual/front.cpp','spectrum.hpp'):
    assert sha(root/n)==sha(old/n)
src=D/'bridge.cpp'
src.write_text('''#include "turn-guard/stream.cpp"
extern "C" int check(const int16_t *pcm,const uint64_t *ids,int count,uint8_t *actions,uint8_t *flags){
    begin_session();
    for(int j=0;j<count;j++){
        actions[j]=observe_frame(pcm+960*j,ids[j]);
        flags[j]=acoustic::history.last;
    }
    return sizeof(acoustic::History);
}
''')
out=D/'candidate.dylib'
subprocess.run(['clang++','-std=c++17','-DGUARD_TARGET','-ffp-contract=off','-O2','-dynamiclib',
                '-I'+str(root),'-I'+str(root/'paired-intent'),src,'-o',out],check=True)
fn=ct.CDLL(str(out)).check
fn.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_void_p]
def check(path,ids,digest):
    assert sha(path)==digest
    x=np.fromfile(path,'<i2')
    ids=np.ascontiguousarray(ids,'<u8')
    assert x.size==len(ids)*960
    act,flags=np.zeros((2,len(ids)),'u1')
    fn(x.ctypes.data,ids.ctypes.data,len(ids),act.ctypes.data,flags.ctypes.data)
    return [(int(ids[i]),int(i+1)*20) for i in np.flatnonzero(act==1)],((np.flatnonzero((flags&7)==5)+1)*20).tolist()
arch=Path('.private/response-scope')
traces={}
for r in load('contracts/evidence/response-scope.json')['rows']:
    for k in ('control','mixed'):
        if k not in r:continue
        f=arch/(r['source']+str(r['id'])+k+'.npz')
        assert sha(f)==r[k]['trace']
        with np.load(f) as a:traces[r[k]['sha']]=a['ids'].copy()
flow=Path('.private/flow-control/trace.json')
assert sha(flow)==load('contracts/evidence/wifi-flow-control.json')['trace']
prior=load('contracts/evidence/acoustic-history.json')
summary=Counter()
lost=[];changed=[]
for r in prior['rows']:
    if r['group']=='flow':ids=[t[2] for t in load(flow)]
    elif r['group']=='device':
        ids=np.zeros(400,'<u8');ids[10:190]=1;ids[190:370]=2
    else:ids=traces[r['sha']]
    cuts,veto=check(r['path'],ids,r['sha'])
    summary['tracks']+=1;summary['frames']+=len(ids)
    if cuts!=list(zip(r['candidateIDs'],r['candidate'])):
        changed.append(dict(path=r['path'],before=r['candidate'],after=cuts,veto=veto))
    if r['lane']=='control' and r['group']!='competing':
        summary['controls']+=1;summary['false']+=len(cuts)
    if r['lane']=='mixed' and r['group'] in ('fit','offline','duplex','quiet','device'):
        for i,e in enumerate(r['events'],1):
            t=dict(cuts).get(i)
            ok=t is not None and 0<=t-e['onset']<300 and (not e['mute'] or t<=e['mute'])
            summary['timely']+=int(ok);summary['events']+=1
            if e['candidate']['status']=='pass' and not ok:lost.append([r['path'],i])
assert summary['tracks']==90 and summary['frames']==37003 and summary['events']==78 and summary['controls']==44
e=load(D/'result.json')
assert sha(D/'trace.json')==e['trace']
cuts,veto=check(D/'pair.pcm',[r[2] for r in load(D/'trace.json')[:1403]],e['pair'])
passed=not lost and not summary['false'] and len(cuts)==1 and cuts[0][0]==2 and 0<=cuts[0][1]-e['onset']<300 and e['confidence']>=10
report=dict(summary=summary,lost=lost,changed=changed,pairedCuts=cuts,pairedVeto=veto,passed=passed,
            source={n:sha(root/n) for n in ('acoustic_history.hpp','pace_commit.hpp','paired-intent/weights.hpp')})
print(report)
with (project/'contracts/evidence/pace-candidate.json').open('x') as out:json.dump(report,out,indent=2)
sys.exit(0 if passed else 1)
