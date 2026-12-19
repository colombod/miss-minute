from pathlib import Path
import numpy as np,sys,wave,os,json
from scipy.signal import resample_poly
sys.path.insert(0,'experiments/neural-overlap')
from signal_io import load,sha,anchor
D=Path('.private/badge-fit')
R=24000
def voice(i):
 x=load(D/f'human{i}.wav')
 x=resample_poly(x[anchor(x):],3,2)[:36000].astype(float)
 assert len(x)==36000 and x.std()>0
 x*=800/x.std()
 x=3200*np.tanh(x/3200.)
 x[-1200:]*=np.linspace(1,0,1200)
 return x
def segment(v):
 # Select a 3.6 s passage with sustained drive around the speaker overlap.
 v=v[:len(v)//240*240]
 rms=np.sqrt((v.reshape(-1,240)**2).mean(axis=1))
 def quality(i):
  s=rms[i+70:i+214].reshape(-1,6)
  return min(np.sqrt(np.mean(s*s,axis=1)))
 i=max(range(0,len(rms)-361,4),key=quality)
 x=v[240*i:240*(i+360)].astype(float)
 assert x.std()>0
 x*=650/x.std()
 x=2900*np.tanh(x/2900.)
 x[:600]*=np.linspace(0,1,600)
 x[-600:]*=np.linspace(1,0,600)
 return x
def main():
 os.umask(0o077)
 items=[]
 for i in range(25):
  # Distinct loudspeaker file per scene. No control audio in the near source.
  path=Path(f'.private/paired-intent/test/{i}-far-lpb.wav')
  x=resample_poly(load(path),3,2)
  f=np.zeros(8*R)
  for j,half in enumerate(np.array_split(x,2)):
   k=R//5+86400*j
   f[k:k+86400]=segment(half)*[.65,.85,1][i%3]
  y=np.zeros(8*R)
  for j,k in enumerate([36000,122400]):
   y[k:k+36000]=voice(i*2+j)
  folder=D/str(i)
  folder.mkdir(exist_ok=True)
  np.rint(f).astype('<i2').tofile(folder/'ref.pcm')
  with wave.open(str(folder/'near.wav'),'wb') as out:
   out.setparams((1,2,R,0,'NONE',''));out.writeframes(np.rint(y).astype('<i2').tobytes())
  items.append(dict(id=i,split='sync' if i==0 else 'fit' if i<=16 else 'test',
      far=sha(path),near=[sha(D/f'human{i*2+j}.wav') for j in (0,1)],speaker=sha(folder/'ref.pcm'),external=sha(folder/'near.wav')))
 assert len({v['far'] for v in items})==25 and len({h for v in items for h in v['near']})==50
 (D/'plan.json').write_text(json.dumps(items,indent=2))
if __name__=='__main__':main()
