"""Bind all three local gate results to the same instrumented image."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from gate_a import require
from gate_c import verify,sha,BASE
from gate_c_noise import verify as verify_noise,plan_for
from gate_c_sources import PROMPTS,ANSWERS
from replay_gate_a import replay as replay_a
from replay_gate_b import replay as replay_b

def replay(folder,image):
    replay_a(folder/'gate-a.jsonl',image)
    replay_b(folder,image)
    binary=image.read_bytes()
    elf=binary[176:180].hex()
    s=json.loads((folder/'session.json').read_text())
    n=json.loads((folder/'challenge.json').read_text())
    require(s['image']==n['image']==sha(binary),'Firmware mismatch')
    require(s['manifest']==sha((folder/'manifest.json').read_bytes()),'Stimulus mismatch')
    manifest=json.loads((folder/'manifest.json').read_text())
    text={str(i):str(i)+'.' for i in range(1,51)}
    text.update({f'ask{i}':p for i,p in enumerate(PROMPTS,1)})
    text.update({f'reply{i}':p for i,p in ANSWERS.items()})
    require({k:v['text'] for k,v in manifest.items()}==text,'Changed script')
    with tempfile.TemporaryDirectory() as tmp:
        plan=plan_for(Path(tmp),n['seed'])
        require([sha(x.tobytes()) for x,_ in plan.values()]==[c['sha'] for c in n['cases']],
                'Changed challenge')
    verify(s,elf)
    verify_noise(n,elf)
    other=json.loads((folder/'repeat.json').read_text())
    require(other['boot']!=s['boot'] and other['manifest']==s['manifest']
            and other['image']==s['image'],'Invalid repeat')
    verify(other,elf)
    prove(n,(s,other),sha(binary))

def prove(n,sessions,digest):
    terms=''
    for session in sessions:
        nums=[int(w['key']) for w in session['words'] if w['key'].isdigit()]
        (a,b),(c,d)=session['boundaries']
        terms+=f"""
example : GateC.accepted ⟨{int(a)}, {int(b)}, {int(c)}, {int(d)}, {nums},
    {len(session['cuts'])}, {len(session['inputs'])}, {session['duplicates']+session['stale']}, {int(session['time'])}⟩ = true := by decide
"""
    count=len(n['cases'])
    terms+=f"""
example : GateC.quiet {sum(t['confidence']>=10 for t in n['cases'])} {count}
    {len(n['cuts'])} {len(n['ducks'])} {sum(n['telemetry']['FDLOSS'])} = true := by decide
"""
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'Results.lean'
        path.write_text((BASE/'contracts/GateC.lean').read_text()+terms)
        subprocess.run([os.environ.get('LEAN','lean'),'-DwarningAsError=true',str(path)],check=True)
    print('Gate C checked',digest)

if __name__=='__main__':replay(Path(sys.argv[1]),Path(sys.argv[2]))
