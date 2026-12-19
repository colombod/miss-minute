"""Read existing local meter traces without playing audio or opening a device."""
import hashlib
import json
from pathlib import Path
import numpy as np
from stop_evidence import reference_stop

def audit(root,number,label):
    trace=Path(f'.private/live-{label}/telemetry.npz')
    archive=root/f'live-0.7.{number}'/('second.json' if label=='two' else 'third.json')
    report=json.loads(archive.read_text())
    events=[]
    with np.load(trace,allow_pickle=False) as t:
        ref=t['ref'].ravel().astype(float)
        assert len(ref)==2*report['frames']
        for event in report['observations']:
            if 'duck' not in event:continue
            t0=event['onset']
            duck=t0+event['duck']
            cut=t0+event['cut']
            assert duck in report['low'] and cut in report['cuts']
            i=int(duck//10)
            before=np.median(ref[int(t0//10)-20:int(t0//10)])
            assert before==event['before']
            start=i
            while start and ref[start-1]<max(2,before*.16):start-=1
            evidence=reference_stop(ref,t0,duck,cut)
            events.append(dict(prompt=event['prompt'],onset=t0,mute=duck,cut=cut,
                previousQuietOffset=event['quiet'],alreadyLowMs=(i-start)*10,
                binsBeforeMute=ref[i-10:i].tolist(),stopEvidence=evidence))
    return dict(version=f'0.7.{number}',source=hashlib.sha256(trace.read_bytes()).hexdigest(),events=events)

if __name__=='__main__':
    root=Path('contracts/evidence')
    print(json.dumps([audit(root,12,'two'),audit(root,13,'three')],indent=2))
