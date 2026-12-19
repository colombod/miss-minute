"""Cross-check an exported 12 kHz speaker monitor against its qualification record.

This is a recording consistency test. It cannot infer the words in arbitrary
answers or prove that a person in the room heard them.
"""
import argparse
import hashlib
import json
from pathlib import Path
import wave

import numpy as np
from compare_numerals import compare, ROOT


def require(ok, label):
    if not ok:
        raise ValueError(label)


def regions(samples, matches):
    # Mark review regions on the external monitor only. 120 is a post-run
    # amplitude display floor, separate from every on-device decision.
    peak = np.max(np.abs(samples.astype(np.int32).reshape(-1,240)),axis=1)
    voiced = np.flatnonzero(peak>120)
    require(voiced.size,'empty speaker recording')
    runs = np.split(voiced,np.flatnonzero(np.diff(voiced)>7)+1)
    for run in runs:
        start,end = int(run[0])*20,(int(run[-1])+1)*20
        hits = [m['number'] for m in matches if m['startMs']-120 < end and
                m['startMs']+730 >= start]
        yield dict(startMs=start,endMs=end,candidates=hits)


def verify(pcm, record):
    require(hashlib.sha256(pcm).hexdigest()==record['speakerSHA256'],'speaker digest')
    samples = np.frombuffer(pcm,'<i2')
    n = record['frames']
    require(n == record['capture']['frames'] and len(samples)==240*n,'capture length')
    require(record['capture']['allZeroFrames']==0,'capture continuity')
    require('MMA1 FDLOSS 0 0 0' in record['meta'] and
            f'MMA1 FDSCOPE {n} 0 2' in record['meta'],'worker loss or additional mute')
    windows = [v.split() for v in record['meta'] if v.startswith('MMA1 FDWINDOW ')]
    require(len(windows)==1 and windows[0][2]=='5' and 0<int(windows[0][3])<=572,'prompt windows')
    prompts = record['observations']
    require([p['prompt'] for p in prompts]==[1,2,4,5,6],'prompt order')
    when = [p['triggerMs'] for p in prompts]
    require(len(record['cuts'])==len(record['low'])==2 and
            all(when[i]<cut<when[i+1] for i,cut in zip((1,3),record['cuts'])),'cut count or position')
    bank = np.fromfile(ROOT/'backend/lib/numerals.pcm','<i2').reshape(99,24000)
    matches = compare(samples,bank,50)
    for m,expected in zip(matches,record['comparison'],strict=True):
        require(m['number']==expected['number'] and abs(m['startMs']-expected['startMs'])<1 and
                abs(m['correlation']-expected['correlation'])<.001 and
                m['correlation']>m['otherPeak'],'numeral or competing match')
    require(all(a['startMs']<b['startMs'] for a,b in zip(matches,matches[1:])),'sequence')
    outside = [r for r in regions(samples,matches) if not r['candidates']]
    require(outside==record['reviewRegions'],'non-count region mismatch')
    for s in outside:
        print('Review non-count audio',s['startMs'],s['endMs'],'ms')
    print('50 ordered matches. Check the spoken answers and transitions by ear.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('record',type=Path)
    parser.add_argument('wav',type=Path)
    args = parser.parse_args()
    with wave.open(str(args.wav),'rb') as f:
        require((f.getnchannels(),f.getsampwidth(),f.getframerate())==(1,2,12000),'speaker format')
        verify(f.readframes(f.getnframes()),json.loads(args.record.read_text()))
