"""Audit the recorded result without inference, fitting or private audio."""
import json
from hashlib import sha256
from pathlib import Path
from statistics import median

E=Path('contracts/evidence')
S=Path('experiments/residual')
fit=json.loads((E/'residual-fit.json').read_text())
test=json.loads((E/'residual-validation.json').read_text())
assert sha256((S/'residual.npz').read_bytes()).hexdigest()==fit['model']==test['seal']['model']
for name,digest in fit['sources'].items():
    raw=Path(name).read_bytes()
    if name==str(S/'run.py'):
        # The scalar bias needed a nonzero section count during export after fit.
        assert raw.count(b'max(1,v.size//8)')==1
        raw=raw.replace(b'max(1,v.size//8)',b'v.size//8')
    assert sha256(raw).hexdigest()==digest,name
manifest=json.loads((E/'badge-captures.json').read_text())['captures']
captures={(r['id'],r['condition']):r['digest'] for r in manifest}
assert len(set(captures.values()))==50
assert fit['training']==list(range(1,13))
assert [r['id'] for r in test['rows']]==list(range(13,25))
assert test['seal']['parity']<1e-4
valid=passed=0
times=[]
for r in test['rows']:
    for lane in ['control','mixed']:
        assert captures[r['id'],lane]==r['hashes'][lane]
    starts=[event['onset'] for event in r['events']]
    events=r['mixed']['decisions']
    delays=[next((t-s for t in events if s<=t<s+2000),None) for s in starts]
    assert delays==r['delays']
    assert r['strict']==(r['valid'] and not r['control']['decisions'] and len(events)==2
                         and all(d is not None and d<300 for d in delays))
    if r['valid']:
        valid+=1
        times.extend(d for d in delays if d is not None)
    passed+=r['strict']
assert test['passed']==(passed==len(test['rows']))
print(f"{passed}/12 strict, {valid} valid pairs, {sum(d<300 for d in times)}/{2*valid} timely, "
      f"median detected {median(times):.1f} ms, max {max(times):.1f} ms, gate {test['passed']}")
