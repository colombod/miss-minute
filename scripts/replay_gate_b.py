"""Recompute acoustic criteria and prove the observed timing predicate in Lean."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from gate_b import check, require, BASE

def replay(folder,binary):
    image=binary.read_bytes()
    digest=hashlib.sha256(image).hexdigest()
    noise,speech=[json.loads((folder/(name+'.json')).read_text()) for name in ['noise','speech']]
    require(noise['boot']==speech['boot'] and noise['noise'] and not speech['noise'],'Wrong sequence')
    for r in [noise,speech]:
        require(r['image']==digest,'Wrong build')
        check(r,image[176:180].hex())
    prove(noise,speech,digest)

def prove(noise,speech,digest):
    terms=[]
    for w in speech['windows']:
        def instant(delay):
            return round((w['onset']+delay)*1000)
        values=[instant(0),instant(w['duck']),instant(w['low'] or 0),instant(w['cut']),
                10 if w['low'] is not None else 0]
        terms.append('GateB.timely '+' '.join(str(v) for v in values))
    # Python checks acoustic observability, simultaneous capture, no false
    # stops and the separate noise control. Lean counts the timely events.
    proof='\ndef observations : List Bool := ['+',\n'.join(terms)+']\n'
    proof+=f"example : GateB.qualifies observations.length {len(speech['cuts'])} (observations.count true) {len(noise['ducks'])+len(noise['cuts'])} = true := by decide\n"
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'Results.lean'
        path.write_text((BASE/'contracts/Duplex.lean').read_text()+proof)
        subprocess.run([os.environ.get('LEAN','lean'),'-DwarningAsError=true',str(path)],check=True)
    print('Gate B timing checked',digest)

if __name__=='__main__':
    replay(Path(sys.argv[1]),Path(sys.argv[2]))
