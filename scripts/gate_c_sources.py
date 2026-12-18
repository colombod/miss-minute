"""Generate all spoken material on the Mac. No system volume changes."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np

PROMPTS = [
    'Count from one to fifty, one number per second.',
    'Stop. What is two plus two?',
    'What color is grass?',
    'Resume counting where you left off.',
    'Stop. How many days in a week?',
    'Continue the count through fifty.',
    'What comes after fifty?',
]
ANSWERS = {2:'Four.',3:'Green.',5:'Seven days.',7:'Fifty one.'}

def make(folder):
    folder.mkdir(exist_ok=False)
    manifest={}
    with tempfile.TemporaryDirectory() as work:
        def render(key,text,voice,rate,target,limit):
            path=Path(work)/'line.aiff'
            subprocess.run(['say','-v',voice,'-r',str(rate),'-o',str(path),text],check=True)
            data=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-ar','24000','-ac','1','-f','s16le','-'])
            x=np.frombuffer(data,'<i2').astype(float)
            active=np.flatnonzero(abs(x)>max(50,abs(x).max()*.015))
            x=x[max(0,active[0]-120):active[-1]+240]
            if len(x)>limit:
                x=np.interp(np.linspace(0,len(x)-1,limit),np.arange(len(x)),x)
            maximum=6000 if key.startswith('ask') else 5000
            x=np.rint(maximum*np.tanh(x*target/(x.std()*maximum))).astype('<i2')
            file=folder/(key+'.pcm')
            file.write_bytes(x.tobytes())
            manifest[key]=dict(text=text,voice=voice,samples=len(x),rms=round(x.std()),
                               sha=hashlib.sha256(x.tobytes()).hexdigest())
        for n in range(1,51):
            render(str(n),str(n)+'.','Samantha',155,1120,11040)
        for i,text in enumerate(PROMPTS,1):
            render('ask'+str(i),text,'Daniel',184,1120,55200)
        for n,text in ANSWERS.items():
            render('reply'+str(n),text,'Samantha',165,1120,30000)
    (folder/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')

if __name__=='__main__':
    make(Path(sys.argv[1]))
