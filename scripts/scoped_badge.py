"""One silent series. No microphone, speaker, network or provider."""
from pathlib import Path
import json,hashlib,os
import numpy as np
from dsp_ab import open_badge,ping,run
os.umask(0o077)
D=Path('.private/wifi-scope')
E=Path('contracts/evidence')
source=json.loads((E/'temporal-quiet.json').read_text())
rows=[]
with (D/'series.started').open('x') as out:out.write('quiet 20,21, control then mixed')
with open_badge() as w:
    boot=ping(w)
    for row in source['rows']:
        for lane in ['control','mixed']:
            assert ping(w)==boot
            path=Path('.private/temporal-quiet')/str(row['id'])/(lane+'.pcm')
            data=np.fromfile(path,'<i2').reshape(-1,2)
            assert hashlib.sha256(data.tobytes()).hexdigest()==row['lanes'][lane]['sha']
            record,_,events=run(w,'FDSCOPE',data)
            m=record['metrics']
            times=((np.flatnonzero(events&8)+1)*20).tolist()
            expected=2 if lane=='mixed' else 0
            ok=m['FDSCOPE']==[400,0,expected] and m['FDLINK'][1]==len(times)==expected
            if expected:ok &= all(0<=t-e['onset']<400 for t,e in zip(times,row['events']))
            result=dict(pair=row['id'],lane=lane,ackMs=times,metrics=m,sha=record['input_sha256'],passed=ok)
            print(row['id'],lane,m['FDSCOPE'],m['FDLINK'],times,ok,flush=True)
            rows.append(result)
    assert ping(w)==boot
with (E/'wifi-scope-badge.json').open('x') as out:
    json.dump(dict(transport='simulated',rows=rows,passed=all(r['passed'] for r in rows),
                   seal=json.loads((D/'seal.json').read_text())),out,indent=2)
