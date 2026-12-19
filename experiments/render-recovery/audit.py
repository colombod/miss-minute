"""Read-only evidence checks. This never launches the detector or accesses hardware."""
import hashlib, json
from pathlib import Path
from datetime import datetime

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(name):return json.loads(Path('contracts/evidence/'+name+'.json').read_text())
q=load('embedded-interrupt')
assert q['passed'] is False
assert datetime.fromisoformat(q['end'])<datetime.fromisoformat('2026-12-16T23:20:25+00:00')
for path,digest in q['hashes'].items():assert sha(path)==digest,path
for row in Path('.private/embedded-interrupt/design.sha').read_text().splitlines():
    digest,path=row.split()
    assert sha(path)==digest
r=q['results']
assert len(r)==13 and all(t['captures']==525 for t in r)
assert [t['name'] for t in r if not t['passed']]==['talk-fan','echo','echo-fan','noise','ask4']
pauses=[p for t in r[:-1] for p in t['pauses']]
delays=[d for t in r[:-1] for d in t['delays']]
assert len(delays)==12 and len(pauses)==20
assert all(d['retained'] and 0<=d['stop']<300 for d in delays)
assert sum(len(t['cuts']) for t in r[:-1])==12
assert len(r[-1]['cuts'])==1
o=load('overlap-audit')
assert o['binary']==q['hashes']['.private/embedded-interrupt/replay']
assert len(o['pairs'])==8
assert all(min(v['rms'])<=v['minimum'] for v in o['legacy'].values())
assert sum(e['distinct'] for p in o['pairs'] for e in p['events'])==6
assert sum(len(p['control_edges']) for p in o['pairs'])==22
a=load('reference-stop-audit')
assert [e['alreadyLowMs'] for t in a for e in t['events']]==[10,140,170]
assert all(e['stopEvidence']['upper'] is None for t in a for e in t['events'])
c=load('recovery-conversation')
assert c['frames']==6060 and len(c['pauses'])==2 and c['duplicates']==0
assert [int(k) for k,n,ratio in c['credits'] if k.isnumeric()]==list(range(1,51))
assert [k for k,n,ratio in c['credits'] if not k.isnumeric()]==['reply2','reply3','reply5','reply7']
assert min(v for k,n,v in c['credits'])==1
assert [k for k,t in c['dropped']]==['8','15']
assert [e[2] for e in c['events'] if e[1]=='checkpoint']==[8,15]
assert [e[2] for e in c['events'] if e[1]=='overshoot']==[51]
assert [x['match'] for x in c['recognized']]==list(range(1,8))
assert c['staleChallenges']==9700
print('Sealed detector unchanged. Offline FAIL, hardware blocked. Overlap, meter and recovery evidence consistent.')
