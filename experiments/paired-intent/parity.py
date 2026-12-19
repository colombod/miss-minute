"""Numerical check on synthetic streams only. No test corpus."""
import ctypes as ct
import torch,numpy as np
from pathlib import Path
import json
from synthesize import P,F
def main():
    lib=ct.CDLL(str(P/'portable.dylib'))
    fn=lib.scores
    fn.argtypes=[ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_void_p]
    fn.restype=None
    with np.load(Path(__file__).parent/'adc-gru.npz',allow_pickle=False) as w:
        model=torch.nn.GRU(F,48,batch_first=True)
        head=torch.nn.Linear(48,1)
        for obj in [model,head]:
            obj.load_state_dict({k:torch.from_numpy(w[k]) for k in obj.state_dict()})
    x=np.random.default_rng(4118).normal(size=(16,400,F)).astype('f')
    x[0]=0
    x[1]=4
    x[2]=-1
    x[3,:,F//3:2*F//3]=-1
    with torch.inference_mode():ref=torch.sigmoid(head(model(torch.from_numpy(x))[0])).numpy().squeeze(-1)
    actual=np.empty_like(ref)
    for row,y,reference in zip(x,actual,ref):
        events=np.zeros(len(y),'u1')
        fn(row.ctypes.data,len(y),y.ctypes.data,events.ctypes.data)
        history=until=0
        for i,p in enumerate(reference,1):
            history=history+1 if p>=.85 else 0
            assert bool(events[i-1])==(history>=3 and i>until)
            if history>=3:until=i+55
    worst=float(np.max(abs(actual-ref)))
    assert worst<.0001,worst
    print('portable vs PyTorch',actual.size,'frames max abs delta',worst)
    (P/'parity.json').write_text(json.dumps(dict(frames=actual.size,maxDelta=worst)))
if __name__=='__main__':main()
