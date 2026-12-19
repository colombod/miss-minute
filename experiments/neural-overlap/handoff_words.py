"""Measure the actual input collected by the mock replacement provider."""
from recognize import words,overlap,local
from signal_io import D,load,anchor,sha
from pathlib import Path
import numpy as np
from scipy.signal import resample_poly,correlate
from collections import Counter
import json
E=Path('contracts/evidence')
H=D/'holdout'
def alignment(x,y):
    # Independent reference match, never fed back to the worker or controller.
    if len(x)<len(y):return 0.
    num=correlate(x,y,mode='valid')
    cs=np.cumsum(np.r_[0.,x.astype(float)**2])
    return float(np.max(num/np.sqrt(1.e-12+(cs[len(y):]-cs[:-len(y)])*np.dot(y,y))))
def main():
    report=json.loads((E/'neural-handoff.json').read_text())
    model=local()
    results=[]
    for row in report['report']:
        i=row['id']
        for k,v in row['hashes'].items():assert sha(H/k)==v
        x=load(H/f'{i}-near.wav')
        near=x[anchor(x):][:32000]
        ref=load(H/f'{i}-ref.wav')
        target=words(model,near)
        cuts=row['overlap']['cuts']
        for item in row['sites']:
            at=item['sample']
            t=at//16
            playback=words(model,ref[at:at+32000])
            match=next((k for k,cut in enumerate(cuts) if t<=cut<t+2000),None)
            result=dict(id=i,time=t,target=len(target),control=bool(row['control']['cuts']),cut=None,retained=0)
            if match is not None:
                d=cuts[match]-t
                # 1.2 s of bounded pre-roll plus room for the entire near clip.
                path=H/f'{i}-overlap-out-{match+1}.pcm'
                actual=resample_poly(np.fromfile(path,dtype='<i2').astype('f')[:4*24000]/32768,2,3)
                found=words(model,actual)
                result.update(cut=d,retained=overlap(found,target),sharedPlayback=overlap(found,playback),
                    uniqueNear=sum(((Counter(target)-Counter(playback))&Counter(found)).values()),
                    generated=len(found),prefix=alignment(actual,near[:8000]),suffix=alignment(actual,near[-8000:]))
            results.append(result)
        print(i,flush=True)
    with (E/'neural-handoff-words.json').open('x') as out:json.dump(results,out,indent=2);out.write('\n')
if __name__=='__main__':main()
