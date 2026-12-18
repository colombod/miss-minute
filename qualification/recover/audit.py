"""Post-run audit of the delivered 44..50 suffix. Does not rescore stops."""
import json
from pathlib import Path
import numpy as np

root=Path(__file__).parent
report=json.loads((root/'recover-wifi.json').read_text())
rows=np.load(root/'rows.npz')['rows']
assert len(rows)==report['metrics']['DCOUNTS'][0]
receipts={}
for tick,age in enumerate(rows['wire'][:,0]):
    if 0<age<255:
        receipts.setdefault(tick-int(age),[]).append(tick)
result=[]
for word in report['words'][-7:]:
    n=int(word['key'])
    pcm=np.fromfile(Path('.private/gate-c-voice')/f'{n}.pcm','<i2').reshape(-1,480)
    offered=np.flatnonzero(abs(pcm).max(axis=1)>65)+word['start']+3
    assert len(offered)==word['credited']
    assert all(len(receipts.get(i,[]))==1 for i in offered)
    ticks=[receipts[i][0] for i in offered]
    assert ticks==sorted(ticks)
    result.append(dict(number=n,voicedFrames=len(ticks),firstReceipt=ticks[0],lastReceipt=ticks[-1]))
assert [x['number'] for x in result]==list(range(44,51))
assert all(a['lastReceipt']<b['firstReceipt'] for a,b in zip(result,result[1:]))
fault,=[t for t,k,v in report['events'] if k=='fault']
resume,=[t for t,k,v in report['events'] if k=='resumeAudio']
assert result[0]['lastReceipt']<fault<resume<result[1]['firstReceipt']
assert not any(k in ('input','epoch') and t>=fault for t,k,v in report['events'])
print(json.dumps(dict(run=report['run'],receiptTickMs=20,fault=fault,resume=resume,
    receiptIntervalMs=20*(result[1]['firstReceipt']-result[0]['lastReceipt']),words=result),indent=2))
