"""One bounded local qualification. Run from repository root."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib, json, subprocess

lab=Path('experiments/interrupt-control')
lock=Path('.private/control-once')
def now():
    return datetime.now(timezone.utc)
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def remaining():
    return (datetime(2026,12,16,19,5,14,tzinfo=timezone.utc)-now()).total_seconds()
freeze=(lock/'freeze').read_text().splitlines()
for line in freeze[1:]:
    expected,file=line.split()
    assert expected==digest(lab/file)
assert remaining()>600
lean=Path('contracts/InterruptControl.lean')
checks=[]
for cmd in [['.private/lean-4.36.0-darwin_aarch64/bin/lean','-DwarningAsError=true',str(lean)],
            ['node',str(lab/'control.test.mjs')],['node','--check',str(lab/'score.mjs')]]:
    checks.append(subprocess.check_output(cmd,text=True,timeout=min(60,remaining()-600)))
with (lock/'scored').open('x') as stamp:
    stamp.write(now().isoformat())
paths=[lean,*sorted(lab.glob('*.mjs')),lab/'once.py',lab/'contract.md',lab/'fixtures.json',
       *(Path('backend/lib')/f for f in ('ima.mjs','vad.mjs','voice-policy.mjs','wire.mjs'))]
report=dict(start=(lock/'scored').read_text(),sha256={str(p):digest(p) for p in paths},checks=checks)
report.update(json.loads(subprocess.check_output(['node',str(lab/'score.mjs')],text=True,timeout=min(120,remaining()))))
report['end']=now().isoformat()
with Path('contracts/evidence/control-once.json').open('x') as out:
    json.dump(report,out,indent=2)
    out.write('\n')
print('passed',report['passed'])
for x in report['results']:
    print(x['name'],x['ok'],len(x['pauses']),len(x['cuts']),x['delays'])
