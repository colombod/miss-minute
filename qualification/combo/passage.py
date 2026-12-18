"""Align the known uninterrupted downlink to the electrical reference before each prompt."""
import numpy as np
from hashlib import sha256

def assess(report,rows,trace,events,folder):
    plans=[(t+3,k) for t,kind,k in events if kind=='passage']
    if plans!=[(600,345),(1674,694)]:return False
    ref=rows['ref'].ravel().astype(float)
    results=[]
    for p,(start,key) in zip((p for p in report['prompts'] if 'stop' in p),plans):
        raw=(folder/f'{key}.pcm').read_bytes()
        pcm=np.frombuffer(raw,'<i2').astype(float).reshape(-1,240)
        env=np.abs(pcm).mean(axis=1)
        rms=np.sqrt((pcm**2).mean(axis=1))
        onset=p['onset']
        j=int(onset//10)
        before=ref[j-50:j]
        nearest=min(trace,key=lambda t:abs(t[0]-onset))
        # TX sequence is one based. Align the previous half-second of
        # speaker drive without using any samples after microphone onset.
        estimate=(nearest[3]-1-start)*2
        if not nearest[3] or not 65<=estimate<len(env)-65:return False
        correlation,index=max((float(np.corrcoef(before,env[i-50:i])[0,1]),i)
                              for i in range(estimate-10,estimate+11))
        # Allow a full extra bin for the fractional microphone onset.
        minimum=float(rms[index:index+31].min())
        remaining=(len(env)-index-1)*10
        p['passage']=dict(start=start,sourceFrame=key,pcmHash=sha256(raw).hexdigest(),
            txSequence=nearest[3],sourceBin=index,correlation=correlation,
            remainingLowerMs=remaining,minRmsNext310ms=minimum,
            preDrive500ms=before.tolist(),expectedRms=rms[index:index+31].tolist())
        results.append(correlation>=.7 and remaining>=300 and minimum>65)
    return len(results)==2 and all(results)
