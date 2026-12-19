"""Measure both physical interruption prompts over continuous badge playback."""
from stop_evidence import strict_stop
import json
import sys
import tempfile
import time
from pathlib import Path
import numpy as np
from acoustic import BASE, open_badge, ping, run
from gate_a import require, volume
from gate_b import check, measure
from gate_c import IMAGE, sha, wav

def verify(row, elf):
    check(row, elf)
    require(not row['noise'] and len(row['ducks'])==20,'Expected exactly 20 mutes')
    for i,window in enumerate(row['windows']):
        require(window['at']==3000+5400*i,'Incorrect timing')
        require(strict_stop(window) and 0<=window['duck']<=window['low']<300,
                f'Prompt {i+1} missed strict 300 ms limit')

def main(output):
    image=IMAGE.read_bytes()
    with tempfile.TemporaryDirectory() as work, open_badge() as badge:
        boot=ping(badge)
        time.sleep(4)
        require(volume(badge)==80,'Expected saved volume 80')
        plan={}
        for i in range(20):
            name='ask2' if i%2==0 else 'ask5'
            pcm=np.fromfile(BASE/'.private/gate-c-voice'/(name+'.pcm'),'<i2')
            plan[3000+i*5400]=wav(Path(work)/f'{i}.wav',pcm)
        row=run(badge,boot,5550,'speech',plan,volume=80,
                inspect=lambda rows,m:measure(rows,m,plan,False))
        require(ping(badge)==boot and volume(badge)==80 and image==IMAGE.read_bytes(),'State changed')
        row.update(boot=boot.split()[2].decode(),image=sha(image),
                   sources=[sha(x.tobytes()) for x,_ in plan.values()])
        with output.open('x') as out:
            json.dump(row,out,indent=2)
        verify(row,image[176:180].hex())

if __name__=='__main__':
    main(Path(sys.argv[1]))
