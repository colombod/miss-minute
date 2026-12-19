"""Offline proxy only. Report exact word occurrences in the known one-word window."""
import json
from pathlib import Path
import numpy as np
from scipy.signal import resample_poly
from recognize import local,words
from short_fetch import F
from signal_io import load
E=Path('contracts/evidence')
def main():
    report=json.loads((E/'neural-stop.json').read_text())
    assert len(report['rows'])==156
    model=local()
    results=[]
    for row in report['rows']:
        i=row['id']
        if 'invalid' in row:continue
        outcome=dict(id=i,original='stop' in words(model,load(F/f'{i}-stop.wav')))
        for lane in ['isolated','mixed']:
            pcm=np.fromfile(F/f'{i}-{lane}.pcm','<i2').reshape(2,28800)
            output=resample_poly(pcm.astype('f')*(11./32768),2,3,axis=1)
            outcome[lane]=['stop' in words(model,x) for x in output]
        results.append(outcome)
        print(i,flush=True)
    with (E/'neural-stop-words.json').open('x') as out:
        json.dump(results,out,indent=2);out.write('\n')
if __name__=='__main__':main()
