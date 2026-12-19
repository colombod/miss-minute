"""Recheck aggregate evidence with the conversation oracle and Lean."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from gate_c import BASE, require, verify, verify_handoff


def check(paths):
    lean = (BASE/'contracts/GateC.lean').read_text()
    boots=set()
    for path in paths:
        trial = json.loads(path.read_text())
        images = {
            'd6b9606e88902d596a6d45902f6301134fb01c5dd7751a9a838c65a05fde7329': 'a814c7c8',
            '7108b2ed9fd4dc630910b0a24a72683b86f1da4adce1f32b806a43b50d671f97':
                '74622fa3',
        }
        require(trial['image'] in images, 'Different instrument')
        verify(trial, images[trial['image']])
        verify_handoff(trial)
        require(trial['boot'] not in boots,'Repeated boot')
        boots.add(trial['boot'])
        numbers = [int(w['key']) for w in trial['words'] if w['key'].isdigit()]
        (a,b),(c,d) = trial['boundaries']
        faults = trial['duplicates']+trial['stale']+sum(trial['telemetry']['FDLOSS'])
        lean += f"""
example : GateC.accepted ⟨{a}, {b}, {c}, {d}, {numbers}, {len(trial['cuts'])},
    {len(trial['inputs'])}, {faults}, {int(trial['time'])}⟩ = true := by decide
"""
        print(path.name, trial['boot'], trial['boundaries'])
        for i,k in enumerate([1,4]):
            onset = trial['external'][k]['onset']
            print('Mute, cut (ms)', round(trial['ducks'][i]-onset), round(trial['cuts'][i]-onset))
    with tempfile.TemporaryDirectory() as work:
        source = Path(work)/'Handoff.lean'
        source.write_text(lean)
        subprocess.run([os.environ.get('LEAN','lean'),'-DwarningAsError=true',str(source)],check=True)


if __name__=='__main__':
    check([Path(p) for p in sys.argv[1:]] or [BASE/'contracts/evidence/handoff'/name for name in ('aligned.json','confirm.json')])
