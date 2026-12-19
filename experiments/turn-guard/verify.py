"""Audit stored decisions without running inference or accessing a device."""
import hashlib
import json
from pathlib import Path
from statistics import median

E=Path('contracts/evidence')
result=json.loads((E/'turn-guard.json').read_text())
prior=json.loads((E/'residual-validation.json').read_text())
for name,digest in result['seal'].items():
    if name.startswith('.private/'):
        continue
    body=Path(name).read_bytes()
    if name.endswith('/stream.cpp'):
        # Spelling of value initialization made explicit for Xtensa GCC.
        body=body.replace(b'guard=playback::Guard{};',b'guard={};')
    assert hashlib.sha256(body).hexdigest()==digest,name
assert len(result['rows'])==len(prior['rows'])==12
delays=[]
passes=0
for row,old in zip(result['rows'],prior['rows']):
    assert row['id']==old['id'] and row['valid']==old['valid']
    for lane in ('mixed','control'):
        assert row[lane]['baseline']==old[lane]['decisions']
    events=row['mixed']['decisions']
    starts=[v['onset'] for v in old['events']]
    ds=[next((t-s for t in events if s<=t<s+2000),None) for s in starts]
    assert ds==row['delays']
    ok=row['valid'] and not row['control']['decisions'] and len(events)==2 and all(d is not None and 0<=d<300 for d in ds)
    assert row['strict']==ok
    passes+=ok
    if row['valid']:
        delays.extend(ds)
assert result['passed']==(passes==12)
assert result['rows'][4]['mixed']['veto']==[[1060,1080]]
assert result['rows'][4]['control']['veto']==[[4780,4780]]
assert [6480,6620] in result['rows'][9]['mixed']['spent']
print(passes,'strict pairs;',len(delays),'verified events; median',median(delays),'max',max(delays),'gate',result['passed'])
