"""One fixed offline qualification. No path to hardware or paid services."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess
def now():return datetime.now(timezone.utc)
def stamp():return now().isoformat()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
base=Path('experiments/two-stage')
lock=Path('.private/two-stage')
out=Path('contracts/evidence/two-stage.json')
assert (lock/'start').read_text().strip()=='2026-12-16T19:23:59Z'
assert now()<datetime.fromisoformat('2026-12-16T20:08:59+00:00') and not out.exists()
for line in (lock/'design.sha').read_text().splitlines():
    digest,file=line.split()
    assert sha(Path(file))==digest
deadline=datetime.fromisoformat('2026-12-16T20:23:59+00:00')
files=[*sorted(base.glob('*.*')),Path('contracts/TwoStage.lean'),Path('scripts/duplex_lab.py'),
       *(Path('experiments/interrupt-control')/i for i in ['controller.mjs','fixtures.json','control.test.mjs']),
       *(Path('backend/lib')/i for i in ['count-progress.mjs','ima.mjs','vad.mjs','wire.mjs','voice-policy.mjs']),
       *(Path('backend/test')/i for i in ['rendered-count.mjs','live-count-replay.mjs']),
       *(Path('.private/eve-audio')/i for i in ['sweep.pcm','stop.pcm','follow.pcm','physical-066.pcm']),
       Path('.private/live-one/reply.s16'),Path('.private/live-three/reply.s16')]
with (lock/'scored').open('x') as marker:marker.write(stamp())
report=dict(start=stamp(),passed=False,checks={})
def run(cmd,data=None):
    left=(deadline-now()).total_seconds()
    if left<=0:raise TimeoutError()
    return subprocess.run(cmd,check=True,input=data,stdout=subprocess.PIPE,text=True,timeout=min(180,left)).stdout
try:
    report['hashes']={str(p):sha(p) for p in files}
    for path in ['experiments/interrupt-control/control.test.mjs','experiments/two-stage/continuity.mjs',
                 'backend/test/rendered-count.mjs','backend/test/live-count-replay.mjs']:
        report['checks'][path]=run(['node',path])
    observations=run(['.private/tools/bin/python',str(base/'prepare.py')])
    results=json.loads(run(['node',str(base/'score.mjs')],observations))
    report['results']=results
    assert len(results)==13
    report['passed']=all(r['passed'] for r in results)
    for r in results:
        print(r['name'],r['passed'],r['edges'],r['vetoed'],len(r['pauses']),len(r['cuts']),r['delays'])
finally:
    report['end']=stamp()
    with out.open('x') as f:json.dump(report,f,indent=2);f.write('\n')
print('Overall pass:',report['passed'])
