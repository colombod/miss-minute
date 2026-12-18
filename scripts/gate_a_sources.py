"""Generate fresh offline speech and commit its hashes before qualification."""
import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path
import numpy as np

def prepare(folder, seed):
    folder.mkdir(exist_ok=False)
    rng = random.Random(seed)
    manifest = []
    for voice, rate, volume in [('Samantha',163,65), ('Daniel',179,72), ('Karen',154,80)]:
        script = folder / (voice + '.txt')
        lines = []
        for i in range(80):
            site = rng.choice('harbor observatory bridge meadow park jetty museum station library market'.split())
            place = rng.choice('Silverton Bristol Hastings Brighton Oxford Aberdeen Portland Kingston'.split())
            hour, minute = rng.randint(1,12), rng.randint(10,59)
            n = rng.randint(10,98)
            lines.append(rng.choice([
                f'At {hour}:{minute} the next train to {place} leaves from platform {i+1}, just beyond the {site}.',
                f'Have you visited the {site} in {place}? The local guide counted {n} visitors there on Monday.',
                f'Rain is likely over {place} after {hour}:{minute}. Wind near the {site} could reach {n} kilometers per hour.',
                f'Look west from the {site} in {place} tonight. The moon will rise at {hour}:{minute}, above a line of clouds.',
                f'For the afternoon walk take bus number {n} from {place}, then follow the path toward the {site}.',
                f'The survey team will gather at {hour}:{minute} near the {site}. Bring {n} sheets of paper and a pencil.',
            ]))
        script.write_text(' '.join(lines))
        audio = script.with_suffix('.aiff')
        subprocess.run(['say','-v',voice,'-r',str(rate),'-f',str(script),'-o',str(audio)],check=True)
        raw = subprocess.check_output(['ffmpeg','-v','error','-i',str(audio),'-ar','24000','-ac','1','-f','s16le','-'])
        x = np.frombuffer(raw,'<i2').astype(float)[:15150*480]
        if len(x)!=15150*480 or x.std()<10:
            raise ValueError(f'Insufficient speech for {voice}, samples {len(x)}')
        # Smooth peak limiting before encoding. Leave natural speech pauses intact.
        x = np.rint(6800*np.tanh(x*1200/(6800*x.std()))).astype('<i2')
        pcm = script.with_suffix('.pcm')
        pcm.write_bytes(x.tobytes())
        row = dict(voice=voice,rate=rate,volume=volume,seed=seed,rms=round(x.std()),
                   peak=int(abs(x).max()),sha256=hashlib.sha256(x.tobytes()).hexdigest())
        print(row,flush=True)
        manifest.append(row)
    (folder/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')

if __name__=='__main__':
    prepare(Path(sys.argv[1]), int(sys.argv[2]))
