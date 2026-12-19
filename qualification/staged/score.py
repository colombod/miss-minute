"""Audit one private live_call.py capture. Content still requires audio review."""
from pathlib import Path
import hashlib,json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'checkpoints'/'scripts'))
from stop_evidence import reference_stop

root=Path(sys.argv[1])
images=Path(sys.argv[2])
r=json.loads((root/'report.json').read_text())
del r['boot']
meta={s.split()[1]:list(map(int,s.split()[2:3] if 'METEREND' in s else s.split()[2:])) for s in r.pop('meta')}
t=np.load(root/'telemetry.npz')
assert len(t['ref'])==r['frames']
cuts=(np.flatnonzero(np.diff(t['cuts'],prepend=0)>0)*20).tolist()
assert cuts==r['cuts']
r['blockedReplies']=[dict(atMs=int(i)*20,reply=int(t['flags'][i]))
    for i in np.flatnonzero(np.diff(t['flags'],prepend=0)) if t['flags'][i]]
r['muteEdgesMs']=(np.flatnonzero(np.diff(t['low'],prepend=0)>0)*20).tolist()
r['telemetryClock']='20 ms sample index, distinct from LIVELOW 10 ms TX measurements'
questions=[o for o in r['observations'] if o['prompt'] in (2,5)]
for o in questions:
    onset=o['onset']
    low=next((x for x in r['low'] if onset<=x<onset+2500),None)
    cut=next((x for x in cuts if onset<=x<onset+2500),None)
    assert reference_stop(t['ref'].ravel(),onset,low,cut)==o['electrical']
    j=int(onset//10)
    o['referenceStartMs']=(j-20)*10
    o['reference10ms']=t['ref'].ravel()[j-20:j+140].tolist()
from anchor import sustained
anchors=r.get('anchors',[])
def anchored(o,a):
    n=a['tick']
    j=int(o['onset']//10)
    return (a['prompt']==o['prompt'] and n*20==o['start'] and
            sustained(t,n,0) and a['ref']==t['ref'][n-5:n].ravel().tolist() and
            2*n<=j<len(t['ref'])*2 and min(t['ref'].ravel()[2*n-10:j+1])>20)
checks=dict(
    driven=len(anchors)==len(questions)==2 and all(anchored(o,a) for o,a in zip(questions,anchors)),
    micEvidence=r.get('capture',{}).get('frames')==r['frames'] and meta['FDAFE'][1]==0 and r['capture']['allZeroFrames']==0,
    prompts=[o['prompt'] for o in r['observations']]==[1,2,4,5,6] and all(o['confidence']>=10 for o in r['observations']),
    healthy=meta['METEREND']==[1] and meta['FDLOSS']==[0,0,0] and meta['GAPS'][:2]==[0,0] and meta['FDSCOPE'][1]==0,
    intendedOnly=len(questions)==len(cuts)==len(r['low'])==meta['LIVELOW'][0]==meta['FDSCOPE'][2]==2 and all(
        o['onset']<=low<=cut<o['onset']+2500 for o,low,cut in zip(questions,r['low'],cuts)),
    stops=len(questions)==2 and all(o['electrical']['status']=='observed' and 0<=o['electrical']['upper']<300 for o in questions))
r.update(metrics=meta,checks=checks,hashes={f:hashlib.sha256(((images if f.startswith('release/') else root)/f).read_bytes()).hexdigest() for f in
    ['telemetry.npz','reply.s16','meter/build/miss-minute-agent.bin','release/build/miss-minute-agent.bin']})
print(json.dumps(r,indent=2,allow_nan=False))
