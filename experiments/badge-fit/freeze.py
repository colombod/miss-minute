from alignment import B,sha
from pathlib import Path
import numpy as np,ctypes as ct,torch,sys,json,subprocess
SRC=Path(__file__).parent
ORIG=Path('experiments/paired-intent')
E=Path('contracts/evidence')
def main():
 report=json.loads((E/'badge-fit.json').read_text())
 dest=SRC/'badge-gru.npz'
 assert sha(dest)==report['sha']
 with np.load(dest,allow_pickle=False) as data,(B/'weights.hpp').open('w') as f:
  print('#pragma once\nnamespace weights {',file=f)
  for k in data.files:
   assert k.isidentifier() and np.isfinite(data[k]).all()
   print('inline constexpr float '+k+'[]={',file=f)
   xs=data[k].ravel()
   for i in range(0,len(xs),8):print(','.join(f'{v:.9e}f' for v in xs[i:i+8])+',',file=f)
   print('};',file=f)
  print('}',file=f)
  model=torch.nn.GRU(96,48,batch_first=True)
  head=torch.nn.Linear(48,1)
  for obj in [model,head]:obj.load_state_dict({k:torch.from_numpy(data[k]) for k in obj.state_dict()})
 subprocess.run(['clang++','-std=c++17','-Wall','-Wextra','-Werror','-O3','-dynamiclib','-I',B,'-I','firmware/main',ORIG/'portable.cpp','-o',B/'frozen.dylib'],check=True)
 x=np.random.default_rng(4118).normal(size=(16,400,96)).astype('f')
 with torch.inference_mode():ref=torch.sigmoid(head(model(torch.from_numpy(x))[0])).numpy().squeeze(-1)
 y=np.zeros_like(ref)
 fn=ct.CDLL(str(B/'frozen.dylib')).scores
 fn.argtypes=[ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_void_p];fn.restype=None
 for row,expected,out in zip(x,ref,y):
  events=np.zeros(400,'u1')
  fn(row.ctypes.data,400,out.ctypes.data,events.ctypes.data)
  run=until=0
  for i,p in enumerate(expected,1):
   run=run+1 if p>=.85 else 0
   assert bool(events[i-1])==(run>=3 and i>until)
   if run>=3:until=i+55
 error=float(abs(y-ref).max())
 assert error<1e-4
 guard=dict(parity=error,frames=y.size,model=sha(dest),library=sha(B/'frozen.dylib'),source=sha(ORIG/'detector.hpp'))
 with (B/'sealed.json').open('x') as out:json.dump(guard,out)
 print(guard)
if __name__=='__main__':main()
