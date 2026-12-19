"""Recheck measured interruption deadlines and count playback without hardware."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
from gate_c import BASE, require, verify, verify_endpoint, verify_handoff
from endpoint_latency import verify as latency
from gate_c_noise import verify as verify_noise

def check(folder):
    def read(name):
        return json.loads((folder/(name+'.json')).read_text())
    conversation=read('conversation')
    elf=conversation['telemetry']['ROOMELF']
    require(conversation['image']=='474660c8febaf736db2be577149511e1797e0cc6fb76b9e052f230fd37103393'
            and elf=='fc83e877','Wrong lab image')
    verify(conversation,elf)
    verify_handoff(conversation)
    verify_endpoint(conversation)
    numbers=[int(w['key']) for w in conversation['words'] if w['key'].isdigit()]
    (a,b),(c,d)=conversation['boundaries']
    proof=(BASE/'contracts/GateC.lean').read_text()
    proof+=f"""
example : GateC.accepted ⟨{a},{b},{c},{d},{numbers},{len(conversation['cuts'])},
    {len(conversation['inputs'])},{conversation['duplicates']+conversation['stale']},
    {int(conversation['time'])}⟩ = true := by decide
"""
    require((folder/'noise.json').is_file(),
            'Not qualified. Noise run stopped. No complete noise evidence for this build.')
    noise=read('noise')
    require(noise['image']==conversation['image'] and noise['boot']!=conversation['boot'],
            'Noise build or boot mismatch')
    verify_noise(noise,elf)
    boots={conversation['boot'],noise['boot']}
    prompts=read('baseline')['sources']
    require(len(prompts)==20 and len(set(prompts))==2 and prompts==prompts[:2]*10,
            'Expected ten alternating pairs')
    for name in ['interruptions','repeat']:
        row=read(name)
        require(row['image']==conversation['image'] and row['boot'] not in boots,'Build or boot mismatch')
        boots.add(row['boot'])
        require(row['sources']==prompts,'Changed interruption prompts')
        latency(row,elf)
        # Truncation preserves a strict integer upper bound for nonnegative delays.
        times=[int(t['low']) for t in row['windows']]
        proof+=f'example : FastMute.accepted {times} = true := by decide\n'
        print(row['boot'],len(times),'interruptions, max ms',max(t['low'] for t in row['windows']))
    with tempfile.TemporaryDirectory() as work:
        source=Path(work)/'Results.lean'
        source.write_text(proof)
        subprocess.run([os.environ.get('LEAN','lean'),'-DwarningAsError=true',str(source)],check=True)

if __name__=='__main__':
    check(BASE/'contracts/evidence/endpoint')
