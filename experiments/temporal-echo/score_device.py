"""Use the existing full-duplex scorer unchanged on both prespecified fixtures."""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,'experiments/duplex-frozen')
import score
D=score.D=Path('.private/temporal-echo')
seal=score.load(D/'seal.json')
for p,digest in seal.items():
    assert score.sha(p)==digest,p
assert (D/'recovery-ended').is_file()
plan=score.load(D/'plan.json')
assert [r['id'] for r in plan]==[20,21]
h=np.load('experiments/residual/residual.npz')['coeff'][::-1].astype(float)
rows=[score.analyze(item,h) for item in plan]
for r in rows:
    print(r['id'],r['clean'],r['count'],[(e['passed'],e['stop']['status'],e['stop']['upper']) for e in r['events']])
result=dict(seal=seal,rows=rows,passed=all(r['passed'] for r in rows))
with (score.E/'temporal-device.json').open('x') as out:
    json.dump(result,out,indent=2,allow_nan=False)
