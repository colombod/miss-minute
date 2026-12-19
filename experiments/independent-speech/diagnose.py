"""Audit saved evidence only. No detector execution."""
from pathlib import Path
import hashlib,json,math,statistics
import numpy as np
E=Path('contracts/evidence')
D=Path('.private/independent-speech')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
d=load(E/'independent-speech.json')
assert d['seal']==load(D/'protocol.lock')
for name,h in d['seal'].items():assert sha(name)==h
assert len(set(r['sha'] for r in d['rows']))==90
for r in d['rows']:assert sha(r['path'])==r['sha']
# Identify the actual extreme, independently of any candidate decisions.
peak=(0,)
for i in range(1,13):
    p=Path(f'.private/response-scope/badge-fit{i}control.npz')
    r=next(r for r in load(E/'response-scope.json')['rows'] if r['group']=='fit' and r['id']==i)
    assert sha(p)==r['control']['trace']
    with np.load(p) as saved:ids,x=saved['ids'],saved['raw']
    for j in range(2,len(ids)):
        if ids[j] and ids[j]==ids[j-1]==ids[j-2]:
            peak=max(peak,(int(sum(x[j-2:j+1,0])),math.ceil(sum(x[j-2:j+1,2])),i,(j+1)*20))
assert peak==(1220431,158,1,7420)
pair=np.fromfile('.private/badge-fit/1/control.pcm','<i2').astype(float).reshape(-1,240,2)
energy=np.mean(pair[732:744]**2,axis=1)**.5
events=[]; first=[]
for r in d['rows']:
    if r['lane']!='mixed' or r['group'] not in ('device','fit','offline','duplex','quiet'):continue
    for i,e in enumerate(r['events'],1):
        choices=[v for v in r['eligible'] if v['id']==i and 0<=v['at']-e['onset']<300
                 and (not e['mute'] or v['at']<=e['mute'])]
        assert choices and choices[0]['at']==e['baseline']['at']
        first.append(choices[0])
        if all(v['B']>=peak[1] and v['R']<=peak[0] for v in choices):
            assert e['candidate']['status']!='pass'
            events.append(dict(track=r['path'],response=i,count=len(choices),
                minB=min(v['B'] for v in choices),maxR=max(v['R'] for v in choices)))
assert len(first)==78 and len(events)==71
assert all(x['U']==peak[0] for x in first)
result=dict(window=peak,energy10msFrom7320=energy.tolist(),
    medianFirstRatio=statistics.median(v['R']/v['U'] for v in first),
    blocked=events,minimumBudget=min(v['minB'] for v in events),maximumResidual=max(v['maxR'] for v in events))
print(result['minimumBudget'],result['maximumResidual'],len(events),sum(v['count'] for v in events))
(E/'independent-speech-diagnosis.json').write_text(json.dumps(result,indent=2))
