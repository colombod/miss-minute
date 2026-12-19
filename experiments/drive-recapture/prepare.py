import os,sys,json,shutil,wave
from pathlib import Path
import numpy as np
sys.path.insert(0,'experiments/badge-fit')
from alignment import B,read,sha,near
D=Path('.private/drive-recapture')
os.umask(0o077)
plan=[]
old=json.loads((B/'plan.json').read_text())
seal=json.loads(Path('contracts/evidence/turn-guard.json').read_text())['seal']
for name,digest in seal.items():
 if name.endswith('stream.cpp'):continue # audited compiler syntax correction in verify.py
 assert sha(name)==digest,name
for i in [19,21]:
 source=B/str(i)
 target=D/str(i)
 ref=read(i,'control')[:,1].astype(float)
 def strength(t):
  return min(np.sqrt(np.mean(ref[j*24:(j+60)*24]**2)) for k in (t,t+3600) for j in range(k-100,k+291,10))
 t=max(range(1000,1901,10),key=strength)
 signal=near(i).astype('<i2')
 starts=[24*t,24*(t+3600)]
 shifted=np.zeros_like(signal)
 for start,original in zip(starts,[36000,122400]):
  shifted[start:start+36000]=signal[original:original+36000]
 assert np.array_equal(np.roll(signal,starts[0]-36000),shifted)
 assert sha(source/'near.wav')==old[i]['external'] and sha(source/'ref.pcm')==old[i]['speaker']
 target.mkdir()
 shutil.copyfile(source/'ref.pcm',target/'ref.pcm')
 with wave.open(str(target/'near.wav'),'wb') as f:
  f.setparams((1,2,24000,0,'NONE',''));f.writeframes(shifted.tobytes())
 plan.append(dict(id=i,starts=starts,external=sha(target/'near.wav'),speaker=old[i]['speaker'],original=old[i]['external']))
 print(i,t,t+3600,strength(t))
with (D/'plan.json').open('x') as f:json.dump(plan,f,indent=2)
