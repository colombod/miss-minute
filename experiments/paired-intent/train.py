"""One fixed fit, no scoring, no test-data access or intermediate checkpoints."""
from pathlib import Path
import datetime,hashlib,time,json
import numpy as np
import torch
from torch import nn
from synthesize import X,P,F,T,COUNT
SRC=Path(__file__).parent
def sha(x):
    with open(x,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    torch.set_num_threads(4)
    torch.manual_seed(4117)
    torch.use_deterministic_algorithms(True)
    rows=np.memmap(X,mode='r',dtype=np.float16,shape=(COUNT,T,F+1))
    count=int((P/'examples.ready').read_text())
    assert 0<count<COUNT*T and int(rows[:,:,F].sum(dtype=np.float64))==count
    model=nn.GRU(F,48,batch_first=True)
    head=nn.Linear(48,1)
    params=list(model.parameters())+list(head.parameters())
    opt=torch.optim.AdamW(params,lr=.002)
    batch=256
    schedule=torch.optim.lr_scheduler.CosineAnnealingLR(opt,16*COUNT//batch,eta_min=.0002)
    files=[P/'train.json',P/'features.dylib',X,Path('firmware/main/spectrum.hpp'),
           *[SRC/n for n in ('train.py','clips.py','synthesize.py','features.hpp','features.cpp','contract.md')]]
    report=dict(hashes={str(f):sha(f) for f in files},torch=torch.__version__,numpy=np.__version__,seed=4117,
                count=COUNT,positive=count,frames=COUNT*T,parameters=sum(p.numel() for p in params),
                started=datetime.datetime.now(datetime.timezone.utc).isoformat(),loss=[])
    with (P/'fit.lock').open('x') as out:json.dump(report,out)
    start=time.monotonic()
    for epoch in range(16):
        model.train()
        order=torch.randperm(COUNT).numpy()
        total=0.
        for j in range(0,COUNT,batch):
            data=torch.from_numpy(rows[order[j:j+batch]].astype('f'))
            opt.zero_grad(set_to_none=True)
            states,_=model(data[:,:,:F])
            logits=head(states).squeeze(-1)
            loss=nn.functional.binary_cross_entropy_with_logits(logits,data[:,:,F])
            assert torch.isfinite(loss)
            loss.backward()
            nn.utils.clip_grad_norm_(params,1.)
            opt.step()
            schedule.step()
            total+=loss.item()*batch
        report['loss'].append(total/COUNT)
        print(epoch+1,total/COUNT,round(time.monotonic()-start,1),flush=True)
    weights=SRC/'adc-gru.npz'
    with weights.open('xb') as f:
        np.savez(f,**{name:p.detach().numpy() for name,p in list(model.named_parameters())+list(head.named_parameters())})
    report.update(seconds=time.monotonic()-start,sha=sha(weights))
    with Path('contracts/evidence/paired-fit.json').open('x') as f:json.dump(report,f,indent=2);f.write('\n')
if __name__=='__main__':main()
