"""Recheck aggregate records and instantiate the GateA theorem on measured values."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from gate_a import BASE, VOLUMES, require, validate

def replay(results, binary, *, wireless=False):
    rows = [json.loads(line) for line in results.read_text().splitlines()]
    require(len(rows)==4 and len({r['boot'] for r in rows})==4, 'Incomplete or reused boot')
    require([r['volume'] for r in rows[1:]]==VOLUMES, 'Wrong volume sequence')
    image=binary.read_bytes()
    sha=hashlib.sha256(image).hexdigest()
    elf=image[176:180].hex()
    saved=rows[0]['telemetry']['ROOMVOL'][1]
    require(rows[0]['source'] is None and rows[0]['volume']==80, 'Missing control')
    declarations=[]
    for i,r in enumerate(rows):
        require(r['image']==sha, 'Image mismatch')
        validate(r,elf,saved,i==0,acoustic_onsets=[w['onset'] for w in r['windows']] if wireless and i==0 else None)
        if i==0:
            continue
        m=r['telemetry']
        require(r['source']['volume']==r['volume'], 'Wrong source volume')
        fields=[int(r['boot'],16),int(sha,16),int(r['source']['sha256'],16),
                r['volume'],min(r['time'],m['ROOMTIME'][0]),m['FDRUN'][1],
                sum(m['FDLOSS']),m['FDAFE'][1]+sum(m['ROOMTIME'][1:]),
                sum(m['ROOMCLIP']),m['ROOMEND'][2],m['FDDUCK'][0]]
        require(all(type(x) is int and x>=0 for x in fields), 'Invalid count')
        declarations.append(f'def trial{i} : GateA.Run := ⟨'+', '.join(map(str,fields))+', true⟩')
    proof="""
example : GateA.qualify trial1 trial2 trial3 true := by
  simp [GateA.qualify, GateA.distinct, GateA.clean, trial1, trial2, trial3]
"""
    with tempfile.TemporaryDirectory() as tmp:
        lean=Path(tmp)/'Evidence.lean'
        lean.write_text((BASE/'contracts/Duplex.lean').read_text()+'\n'+'\n'.join(declarations)+proof)
        subprocess.run([os.environ.get('LEAN','lean'),'-DwarningAsError=true',str(lean)],check=True)
    print('Gate A evidence checked against',sha)

if __name__=='__main__':
    replay(Path(sys.argv[1]), Path(sys.argv[2]))
