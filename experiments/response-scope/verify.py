"""Read-only evidence check. No inference."""
from pathlib import Path
import collections,json,hashlib
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
D=Path('.private/response-scope')
a=json.loads(Path('contracts/evidence/response-scope.json').read_text())
assert a['passed'] and a['audit'] and not a['failed']
assert a['seal']==json.loads((D/'once.lock').read_text())
for name,h in a['seal'].items():assert sha(name)==h,name
seen=set()
groups=collections.Counter()
controls=0
for r in a['rows']:
    for k in ('control','mixed'):
        if k not in r:continue
        v=r[k]
        assert v['verified'] and sha(D/(r['source']+str(r['id'])+k+'.npz'))==v['trace']
        assert sha(Path('.private')/r['source']/str(r['id'])/(k+'.pcm'))==v['sha']
        seen.add(v['sha'])
        if r['group']=='competing':continue
        if k=='control':
            assert not v['cuts']
            controls+=1
        elif r['group'] in ('offline','duplex','fit','quiet'):
            groups[r['group']]+=1
            assert v['responses']==[1,2] and len(v['cuts'])==2
            for i,(t,on) in enumerate(zip(v['cuts'],r['onsets'])):
                assert 0<=t-on<300
                assert all(t<=m for m in v['mutes'] if 200+3600*i<=m<3800+3600*i)
assert len(seen)==85 and controls==41 and groups==dict(offline=12,duplex=11,quiet=2,fit=12)
print(len(seen),controls,groups)
