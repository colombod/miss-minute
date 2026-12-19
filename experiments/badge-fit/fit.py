"""One fixed adaptation. No access to held-out audio in this process."""
from pathlib import Path
import numpy as np,torch,ctypes as ct,json,time,os
from alignment import labels,read,sha,B,near
SRC=Path(__file__).parent
ORIGINAL=Path('experiments/paired-intent/adc-gru.npz')
def feature(pair):
 fn=ct.CDLL('.private/paired-intent/features.dylib').extract
 fn.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_void_p];fn.restype=None
 m,r=map(np.ascontiguousarray,pair.T)
 out=np.empty((400,96),'f')
 fn(m.ctypes.data,r.ctypes.data,400,out.ctypes.data)
 return out
def examples(i):
 info=labels(i)
 y=np.zeros(192000)
 voice=near(i)
 for e,k in zip(info['events'],[36000,122400]):
  n=e['start']
  y[n:n+36000]=voice[k:k+36000]
 rms=np.sqrt((y.reshape(-1,480)**2).mean(axis=1))
 target=(rms>.1*np.percentile(rms,90)).astype('f')
 return info,[(feature(read(i,'control')),np.zeros(400,'f')),(feature(read(i,'mixed')),target)]
def main():
 os.umask(0o077)
 torch.set_num_threads(3)
 torch.manual_seed(4117);torch.use_deterministic_algorithms(True)
 assert sha(ORIGINAL)=='c8cd6f0d3cc872e993df8d03049e15847051ccd435e81e9d5b1c8d44aa6a5dac'
 assert (B/'complete').is_file()
 pairs=[];measurements=[]
 for i in range(1,17):
  info,both=examples(i)
  measurements.append(info)
  if info['valid']:pairs.extend(both)
 report=dict(source=sha(ORIGINAL),training=measurements,validPairs=len(pairs)//2,seed=4117,
     inputs={str(p):sha(p) for p in (SRC/'fit.py',SRC/'alignment.py',SRC/'protocol.md',B/'plan.json')})
 print('usable pairs',len(pairs)//2,flush=True)
 with (B/'training-audit.json').open('x') as out:json.dump(report,out,indent=2)
 if len(pairs)<24:raise RuntimeError('Insufficient synchronized data. Fit not started.')
 x,y=[torch.from_numpy(np.stack(rows)) for rows in zip(*pairs)]
 model=torch.nn.GRU(96,48,batch_first=True)
 head=torch.nn.Linear(48,1)
 with np.load(ORIGINAL,allow_pickle=False) as w:
  for obj in [model,head]:obj.load_state_dict({k:torch.from_numpy(w[k]) for k in obj.state_dict()})
 params=[*model.parameters(),*head.parameters()]
 opt=torch.optim.AdamW(params,lr=.001)
 with (B/'fit.lock').open('x') as out:out.write(str(time.time()))
 losses=[]
 for epoch in range(48):
  opt.zero_grad(set_to_none=True)
  loss=torch.nn.functional.binary_cross_entropy_with_logits(head(model(x)[0]).squeeze(-1),y)
  assert torch.isfinite(loss)
  loss.backward()
  torch.nn.utils.clip_grad_norm_(params,1.)
  opt.step()
  losses.append(loss.item())
 dest=SRC/'badge-gru.npz'
 with dest.open('xb') as f:
  np.savez(f,**{k:v.detach().numpy() for k,v in [*model.named_parameters(),*head.named_parameters()]})
 report.update(losses=losses,sha=sha(dest),frames=y.numel(),positive=int(y.sum()))
 with Path('contracts/evidence/badge-fit.json').open('x') as out:json.dump(report,out,indent=2)
 print('fit sealed',report['sha'])
if __name__=='__main__':main()
