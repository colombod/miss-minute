"""Measured arrival from known sources only, independent of the classifier."""
from pathlib import Path
import numpy as np,wave,json,hashlib
B=Path('.private/badge-fit')
HZ=24000
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def near(i):
 with wave.open(str(B/str(i)/'near.wav'),'rb') as f:
  return np.frombuffer(f.readframes(f.getnframes()),'<i2').astype(float)
def read(i,lane):
 return np.fromfile(B/str(i)/(lane+'.pcm'),'<i2').reshape(-1,2)
def match(m,x):
 n=1<<(len(m)+len(x)).bit_length()
 q=np.fft.rfft(m,n)*np.fft.rfft(x,n).conj()
 f=np.fft.rfftfreq(n,1/HZ)
 z=np.fft.irfft(q/(np.abs(q)+1.e-8)*((f>=180)&(f<=6800)),n)[:len(m)-len(x)+1]
 return abs(z)/max(1e-10,np.median(abs(z)))
def labels(i):
 a,b=read(i,'control'),read(i,'mixed')
 x=near(i)
 src=np.fromfile(B/str(i)/'ref.pcm','<i2').astype(float)
 result=dict(id=i,events=[],valid=True,hashes={k:sha(B/str(i)/(k+'.pcm')) for k in ('control','mixed')})
 for name,data in [('control',a),('mixed',b)]:
  assert data.shape==(192000,2)
  trace=match(data[:,1],src[:144000])
  result[name]=dict(refLag=int(np.argmax(trace)),peak=float(trace.max()),micRms=float(np.std(data[:,0])))
  result['valid'] &= trace.max().item()>=10
 # Offline labeling only. Match speaker clocks before canceling the paired
 # control, so the loudspeaker cannot win the search for the near source.
 shift=result['mixed']['refLag']-result['control']['refLag']
 aligned=np.roll(a.astype(float),shift,axis=0)
 residual=b[:,0].astype(float)-aligned[:,0]
 result['refErrorRms']=float(np.std(b[:,1]-aligned[:,1]))
 for start in [36000,122400]:
  clip=x[start:start+36000]
  lo=start-HZ
  hi=start+len(clip)+HZ
  mixed=match(residual[lo:hi],clip)
  control=match(aligned[lo:hi,0],clip)
  k=int(mixed.argmax())
  at=lo+k
  rms=lambda y:np.sqrt(np.mean(y.astype(float).reshape(-1,240)**2,axis=1))
  activity=rms(clip)
  j=next(j for j in range(len(activity)-5) if activity[j]>.1*np.percentile(activity,90) and np.count_nonzero(activity[j:j+5]>.1*np.percentile(activity,90))>=3)
  onset=at+j*240
  reference=rms(b[:,1])
  drive=b[onset-1440:onset+7200,1].astype(float)
  ratio=float(np.min(np.sqrt(np.mean(drive.reshape(6,1440)**2,axis=1)))/max(1,np.percentile(reference,90)))
  background=float(np.max(control[max(0,k-24):k+25]))
  result['events'].append(dict(start=at,delta=at-start,onset=onset/24,peak=float(mixed[k]),background=background,drive=ratio))
  result['valid'] &= bool(mixed[k]>=10 and mixed[k]>background and ratio>.1)
 result['skew']=abs(result['events'][0]['delta']-result['events'][1]['delta'])/24
 result['valid'] &= result['skew']<=20
 return result
if __name__=='__main__':
 import sys
 print(json.dumps(labels(int(sys.argv[1]))))
