"""Read-only replay of the exact staged classifier through the new playback ID mapping."""
from pathlib import Path
import ctypes as ct,hashlib,json,subprocess
import numpy as np
import sys
D=Path(sys.argv[1]) if len(sys.argv)>1 else Path('.private/pause-wifi/pause-sim')
root=D/'main'
arch=Path('.private/response-scope')
out=D/'host.dylib'
src=D/'bridge.cpp'
src.write_text('''#include "reply_scope.hpp"
#include "turn-guard/stream.cpp"
extern "C" int check(const int16_t *pcm,const uint64_t *ids,uint8_t *actions,const uint8_t *pause){
    begin_session();
    fd::ReplyScope dispatch;
    for(unsigned j=0;j<400;j++){
        unsigned flags=ids[j]?(35|(ids[j]!=dispatch.active?64:0)):2;
        if(!ids[j])dispatch.retire();
        unsigned active=dispatch.tick(pause[j]?0:flags);
        if(active!=ids[j])return 1;
        actions[j]=observe_frame(pcm+960*j,active);
        if(actions[j]==1){
            if(dispatch.request(active,j+1,j+1)!=1||dispatch.request(active,j+1,j+2))return 2;
        }
    }
    auto prior=dispatch.active;
    dispatch.retire();
    if(dispatch.request(prior,10,11)||dispatch.select(99)<=prior||dispatch.request(prior,10,11))return 3;
    return 0;
}
''')
subprocess.run(['clang++','-std=c++17','-DGUARD_TARGET','-ffp-contract=off','-O2','-dynamiclib','-I'+str(root),'-I'+str(root/'paired-intent'),src,'-o',out],check=True)
fn=ct.CDLL(str(out)).check
fn.argtypes=[ct.c_void_p]*4
count=windows=0
for r in json.loads(Path('contracts/evidence/response-scope.json').read_text())['rows']:
    for k in ('control','mixed'):
        if k not in r:continue
        f=Path('.private')/r['source']/str(r['id'])/(k+'.pcm')
        pcm=np.fromfile(f,'<i2')
        assert hashlib.sha256(pcm.tobytes()).hexdigest()==r[k]['sha']
        with np.load(arch/(r['source']+str(r['id'])+k+'.npz')) as trace:
            ids=trace['ids'];actions=np.zeros(400,'u1')
            pause=np.zeros(400,'u1')
            assert fn(*(x.ctypes.data for x in [pcm,ids,actions,pause]))==0
            assert np.array_equal(actions,trace['actions']),(r['source'],r['id'],k)
            # Mask transport presence only, never modify archived mic or reference.
            for j in np.flatnonzero(actions==1):
                if j>=3 and np.all(ids[j-3:j+1]==ids[j]):
                    pause[j-2:j+1]=1
                    windows+=1
            assert fn(*(x.ctypes.data for x in [pcm,ids,actions,pause]))==0
            assert np.array_equal(actions,trace['actions'])
            count+=1
assert count==85 and windows>0
print(windows,'synthetic three-frame transport pauses over recorded decisions')
print('Exact scoped decisions on all',400*count,'frames')
