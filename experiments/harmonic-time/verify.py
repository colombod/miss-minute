"""Read-only audit of classifications and the Boolean collision certificate."""
import json,hashlib,collections
from pathlib import Path
E=Path('contracts/evidence')
D=Path('.private/harmonic-time')
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
d=load(E/'harmonic-time.json')
assert d['seal']==load(D/'protocol.lock')
for name,h in d['seal'].items():assert sha(name)==h,name
rows=d['rows']
assert len(rows)==len(set(r['sha'] for r in rows))==90
assert sum(r['frames'] for r in rows)==37003
def code(x):
    return sum(1<<i for i,b in enumerate((x['strong']>=2,x['moderate']>=2,
        x['residual']>.5,x['reference']>.5,x['concentration']>=.9)) if b)
def label(x):
    mask=code(x)
    return ('tracking' if mask&1 else 'harmonic' if mask&14==14 else
            'transient' if mask&20==16 else 'unresolved')
flow=rows[-1]
assert flow['group']=='flow'
assert flow['opportunities']==[{k:v for k,v in x.items() if k!='id'} for x in flow['eligible']]
echo=[code(x) for x in flow['eligible']]
assert len(echo)==45
same=[];initial=[];proxies=[]
for r in rows:
    assert sha(r['path'])==r['sha']
    assert [x['at'] for x in r['eligible'] if label(x)=='unresolved']==r['candidate']
    assert sum(r['windowCounts'].values())==r['frames']-2
    for x in r['eligible']+r['baselineFeatures']:
        assert label(x)==x['tag']
    if 'proxy' in r:proxies.append(r['proxy']['tag'])
    if r['lane']!='mixed' or r['group'] not in ['device','quiet','duplex','offline','fit']:continue
    for i,e in enumerate(r['events'],1):
        choices=[x for x in r['eligible'] if x['id']==i and 0<=x['at']-e['onset']<300
                 and (not e['mute'] or x['at']<=e['mute'])]
        assert choices and choices[0]['at']==e['baseline']['at']
        initial.append(choices[0])
        if all(code(x) in echo for x in choices):
            assert e['candidate']['status']!='pass'
            same.append((r['path'],i,[code(x) for x in choices]))
assert len(initial)==78 and len(same)==7 and sum(len(x[2]) for x in same)==23
assert sum(x['shared'] for x in initial)==8 and sum(x['shared'] for x in flow['eligible'])==29
assert len(proxies)==3 and proxies.count('transient')==1
print('Echo masks',sorted(set(echo)))
print('Collisions',same)
print('Initial conflicts',sum(code(x) in echo for x in initial))
print(d['summary'])
import ast,re
lean=Path('contracts/HarmonicCollision.lean').read_text()
masks,events=[ast.literal_eval(x) for x in re.findall(r'^\s*(\[.*\])$',lean.replace('Nat := [','Nat :=\n['),re.M)]
assert sorted(set(echo))==masks and [x[2] for x in same]==events
