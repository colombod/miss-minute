"""One sealed evaluation. Inputs are never sent to any external service."""
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,hashlib,ast,re
import numpy as np
root=Path('.private')
lab=root/'eve-audio'
src=Path('scripts/duplex_lab.py')
lock=root/'embedded-interrupt'
base=Path('experiments/embedded-interrupt')
out=Path('contracts/evidence/embedded-interrupt.json')
manifest=Path('experiments/interrupt-control/fixtures.json')
tree=ast.parse(src.read_text())
tree.body=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in ('read','stimulus')]
exec(compile(tree,str(src),'exec'))
def now():return datetime.now(timezone.utc)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(b):
    if not b: raise RuntimeError('incomplete qualification')
def run(cmd,data=None):
    left=(datetime.fromisoformat('2026-12-16T23:20:25+00:00')-now()).total_seconds()
    require(left>0)
    return subprocess.run(cmd,check=True,input=data,stdout=subprocess.PIPE,timeout=min(120,left)).stdout.decode()
def observe(item):
    name=item['name']
    for file,h in item['files'].items():require(sha(root/file)==h)
    if name.startswith('ask'):
        mic=np.zeros(240000)
        clip=np.fromfile(root/next(iter(item['files'])),dtype='<i2').astype(float)/11
        mic[48000:48000+len(clip)]=clip
        ref=np.zeros_like(mic)
    else:mic,ref=stimulus(name).T
    stream=np.stack([mic.reshape(-1,480),ref.reshape(-1,480)],axis=1).round().astype('<i2')
    rows=run([lock/'replay'],stream.tobytes())
    with (lock/(name+'.trace')).open('x') as f:f.write(rows)
    metrics=np.array([list(map(float,row.split())) for row in rows.splitlines()])
    require(metrics.shape==(500,11) and np.isfinite(metrics).all())
    require(np.array_equal(metrics[:,0],np.arange(1,501)))
    timings=metrics[:,2]
    report['host_us'][name]=dict(mean=round(timings.mean(),2),p99=round(np.percentile(timings,99),2),max=float(timings.max()))
    return dict(name=name,edges=[int(t*20) for t in metrics[metrics[:,1]==1,0]])
require(now()<datetime.fromisoformat('2026-12-16T23:05:25+00:00') and not out.exists())
for line in (lock/'design.sha').read_text().splitlines():
    digest,file=line.split()
    require(sha(Path(file))==digest)
log=(lock/'build.log').read_text()
require('state=25696' in log and 'elf32-xtensa' in (lock/'target.asm').read_text())
stack=(lock/'target.su').read_text().splitlines()
require(len(stack)>=4 and all(r.endswith('static') for r in stack))
stack_upper=sum(int(r.split('\t')[1]) for r in stack)
require(stack_upper<=2048)
checks=['experiments/interrupt-control/control.test.mjs','experiments/two-stage/continuity.mjs',
        'backend/test/rendered-count.mjs','backend/test/live-count-replay.mjs']
files=[*sorted(base.glob('*.*')),manifest,src,lock/'replay',lock/'target.o',
       *(Path(p) for p in checks),Path('experiments/interrupt-control/controller.mjs'),
       Path('experiments/two-stage/score.mjs'),Path('experiments/two-stage/loop.mjs'),
       *(Path('backend/lib')/f for f in ('ima.mjs','voice-policy.mjs','vad.mjs','wire.mjs','count-progress.mjs')),
       *(lab/f for f in ('stop.pcm','follow.pcm','sweep.pcm','physical-066.pcm')),
       root/'live-one/reply.s16',root/'live-three/reply.s16']
with (lock/'scored').open('x') as marker:marker.write(now().isoformat())
report=dict(start=now().isoformat(),passed=False,host_us={},checks={},state_bytes=25696,
            static_frames_sum=stack_upper,build=log.splitlines()[0:1]+log.splitlines()[-14:])
try:
    report['hashes']={str(p):sha(p) for p in files}
    for path in checks:report['checks'][path]=run(['node',path])
    observations=[observe(item) for item in json.loads(manifest.read_text())]
    results=json.loads(run(['node','experiments/two-stage/score.mjs'],json.dumps(observations).encode()))
    report['results']=results
    require(len(results)==13 and results[-1]['name']=='ask4')
    report['passed']=all(r['passed'] for r in results[:-1]) and all(v['max']<20000 for v in report['host_us'].values())
    for r in results:
        print(r['name'],r['passed'],r['edges'],r['vetoed'],len(r['pauses']),len(r['cuts']),[(d['stop'],d['confirmed']) for d in r['delays']])
finally:
    report['end']=now().isoformat()
    with out.open('x') as f:json.dump(report,f,indent=2);f.write('\n')
print('Overall pass excluding ask4:',report['passed'])
