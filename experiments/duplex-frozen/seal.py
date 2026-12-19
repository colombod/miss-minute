import json,sys
from pathlib import Path
sys.path.insert(0,'experiments/badge-fit')
from alignment import sha
S=Path('experiments/duplex-frozen')
D=Path('.private/duplex-frozen')
F=Path('firmware/main')
T=D/'target/main'
def load(p):return json.loads(Path(p).read_text())
paths=[*S.glob('*.py'),S/'protocol.md',D/'plan.json',D/'target/build-dsp-ab/miss-minute-agent.bin',
       Path('experiments/residual/residual.npz'),Path('scripts/stop_evidence.py'),Path('scripts/dsp_ab.py'),
       Path('experiments/badge-fit/acquire.py'),Path('experiments/badge-fit/alignment.py')]
for name in ['main.cpp','CMakeLists.txt','duplex.inc','duplex.hpp','dsp_ab.inc','frozen_duplex.inc','spectrum.hpp']:
    assert sha(F/name)==sha(T/name)
    paths.append(F/name)
for name in ['turn-guard/guard.hpp','turn-guard/stream.cpp','residual/front.cpp','paired-intent/detector.hpp','paired-intent/features.hpp']:
    p=Path('experiments')/name
    assert sha(p)==sha(T/name)
    paths.append(p)
assert sha(T/'paired-intent/weights.hpp')==load('contracts/evidence/turn-guard.json')['seal']['.private/residual/weights.hpp']
paths.append(T/'paired-intent/weights.hpp')
with (D/'seal.json').open('x') as out:json.dump({str(p):sha(p) for p in paths},out,indent=2)
