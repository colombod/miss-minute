from pathlib import Path
import numpy as np
from anchor import sustained
b=Path(__file__).parent
sample=np.zeros(16,dtype=[('ms','i4'),('ref','i4',2),('cuts','i4'),('low','i4')])
sample['ms']=np.arange(16)*20
sample['ref']=100
for k in [2,5]:
 sample['ref'][4,1]=0
 assert not any(sustained(sample,i,0) for i in range(1,10))
 assert sustained(sample,10,0)
 sample['low'][9]=1
 assert not sustained(sample,10,0)
 sample['low'][9]=0
for name in ['live-history','live-qualified']:
 a=np.load(b.parent/name/'telemetry.npz')
 f=np.zeros(len(a['ref']),dtype=sample.dtype)
 for key in sample.dtype.names:f[key]=a[key]
 import json
 obs=json.loads((b.parent/name/'report.json').read_text())['observations']
 for j in [1,3]:
  start=obs[j-1]['start']//20
  old=obs[j]['start']//20
  candidates=[i for i in range(start+5,old+1) if sustained(f,i,start)]
  print(name,obs[j]['prompt'],'old trigger eligible',old in candidates,'driven windows before launch',len(candidates))
  assert candidates
print('PASS quiet re-anchor, mute exclusion and historical playback checks')
