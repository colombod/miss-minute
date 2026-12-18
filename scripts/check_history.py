"""Read-only comparison with the frozen decisions, including vetoed opportunities."""
from pathlib import Path
import ctypes as ct, hashlib, json, subprocess, sys
from collections import Counter
import numpy as np

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def load(path):
    return json.loads(Path(path).read_text())

stage=Path(sys.argv[1])
root=stage/'main'
ledger=Path('contracts/evidence/acoustic-history.json')
prior=load(ledger)
for name,h in prior['seal'].items():
    assert sha(name)==h,name
for name in ['paired-intent/detector.hpp','paired-intent/weights.hpp','paired-intent/features.hpp',
             'turn-guard/temporal.hpp','turn-guard/guard.hpp','spectrum.hpp']:
    assert sha(root/name)==prior['seal'][str(Path('.private/flow-control/shadow/main')/name)]
assert sha(root/'acoustic_history.hpp')==sha('firmware/main/acoustic_history.hpp')
src=stage/'bridge.cpp'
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
out=stage/'host.dylib'
subprocess.run(['clang++','-std=c++17','-DGUARD_TARGET','-ffp-contract=off','-O2','-dynamiclib',
                '-I'+str(root),'-I'+str(root/'paired-intent'),src,'-o',out],check=True)
fn=ct.CDLL(str(out)).check
measure=ct.CDLL('.private/independent-speech/probe.dylib').measure
screen=ct.CDLL('.private/acoustic-history/screen.dylib').apply_screen
ptr=ct.c_void_p
measure.argtypes=fn.argtypes=[ptr,ptr,ct.c_int,ptr,ptr]
screen.argtypes=[ptr,ptr,ct.c_int,ptr,ptr,ptr]
measure.restype=screen.restype=None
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
counts=Counter()
events=Counter()
for r in prior['rows']:
    path=Path(r['path'])
    assert sha(path)==r['sha']
    if r['group']=='flow':
        ids=np.array([t[2] for t in load(flow)],'<u8')
    elif r['group']=='device':
        ids=np.zeros(400,'<u8')
        ids[10:190]=1
        ids[190:370]=2
    else:
        ids=traces[r['sha']]
    pcm=np.fromfile(path,'<i2')
    n=len(ids)
    assert ids.dtype==np.dtype('<u8') and ids.flags.c_contiguous and n==r['frames'] and pcm.size==960*n
    actions,flags,expected,features,novel,old=np.zeros((6,n),'u1')
    raw=np.zeros((n,5),'f8')
    args=pcm.ctypes.data,ids.ctypes.data,n
    size=fn(*args,actions.ctypes.data,flags.ctypes.data)
    measure(*args,old.ctypes.data,raw.ctypes.data)
    assert ((np.flatnonzero(old==1)+1)*20).tolist()==r['baseline']
    # The sealed screen consults harmonic bits only on proposals. Reconstruct
    # these from the ledger independently of the new implementation.
    assert ((np.flatnonzero(flags)+1)*20).tolist()==[x['at'] for x in r['eligible']],path
    for x in r['eligible']:
        j=x['at']//20-1
        assert ids[j]==x['id'] and bool(flags[j]&8)==x['novel'],(path,j)
        features[j]={'tracking':1,'harmonic':14,'transient':16,'unresolved':0}[x['tag']]
        code=1 if x['at'] in r['candidate'] else {'tracking':2,'harmonic':3,'transient':4}[x['tag']]
        assert flags[j]&7==code,(path,j)
        counts[['','accepted','tracking','harmonic','transient'][code]]+=1
    screen(raw.ctypes.data,ids.ctypes.data,n,features.ctypes.data,expected.ctypes.data,novel.ctypes.data)
    assert np.array_equal(actions,expected),path
    assert ((np.flatnonzero(actions==1)+1)*20).tolist()==r['candidate'] and ids[actions==1].tolist()==r['candidateIDs']
    counts['searched']+=int(np.count_nonzero(flags&16))
    counts['frames']+=n
    if r['lane']=='control' and r['group']!='competing':
        assert not r['candidate']
        counts['controls']+=1
    if r['group']=='flow':assert len(r['eligible'])==45
    if r['lane']=='mixed' and r['group'] in ('fit','offline','duplex','quiet','device'):
        events.update(x['candidate']['status'] for x in r['events'])
assert len(set(r['sha'] for r in prior['rows']))==len(prior['rows'])==90
assert counts['controls']==44 and counts['frames']==37003
assert events=={'pass':73,'late':2,'miss':1,'afterMute':2}
print(json.dumps(dict(stage=stage.name,ledger=sha(ledger),recordings=90,counts=counts,events=events,hostBytes=size)))
