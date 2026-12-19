"""CPU-only stream boundary. No network, provider or listening device."""
import subprocess,struct,os,time,pathlib
import numpy as np
import onnxruntime as rt
from signal_io import D
SILERO=pathlib.Path('backend/node_modules/@ricky0123/vad-node/dist/silero_vad.onnx')
class Separator:
    def __init__(self):
        self.p=subprocess.Popen(['sh','experiments/neural-overlap/worker.sh'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def __enter__(self):return self
    def __exit__(self,typ,val,tb):
        if typ is None:
            self.p.stdin.write(bytes(4));self.p.stdin.close()
            if self.p.wait(timeout=10):raise RuntimeError('worker exited with error')
        else:self.p.kill();self.p.wait()
    def start(self,count):
        self.p.stdin.write(struct.pack('>i',count*4))
        self.remaining=count
    def push(self,m,r):
        assert self.remaining and len(m)==len(r)==512
        self.remaining-=1
        data=np.stack([m.reshape(4,128),r.reshape(4,128)],axis=1).astype('<f4')
        self.p.stdin.write(data.tobytes());self.p.stdin.flush()
        out=self.p.stdout.read(512*4)
        if len(out)!=2048:raise RuntimeError('incomplete worker output')
        a=np.frombuffer(out,dtype='<f4')
        if not np.isfinite(a).all():raise RuntimeError('nonfinite output')
        return a
def factory():
    o=rt.SessionOptions()
    o.intra_op_num_threads=1;o.inter_op_num_threads=1
    return rt.InferenceSession(str(SILERO),sess_options=o,providers=['CPUExecutionProvider'])
class Speech:
    def __init__(self,model):
        self.model=model
        self.h=np.zeros((2,1,64),np.float32);self.c=self.h.copy()
        self.sr=np.array([16000],np.int64)
        self.run=self.ms=self.until=0
        self.events=[]
        self.active=[]
    def push(self,frame):
        self.ms+=32
        score,self.h,self.c=self.model.run(None,dict(input=frame.reshape(1,512),sr=self.sr,h=self.h,c=self.c))
        x=frame.astype(float)
        y=x[2:]+x[:-2];x=x[1:-1]
        xx=x@x
        clear=bool(np.any(frame)) and not (xx>0 and (x@y)**2>.999*xx*(y@y))
        self.run=self.run+1 if clear and score.item()>=.85 else 0
        if self.run>=3:
            self.active.append(self.ms)
            if self.ms>self.until:
                self.events.append(self.ms)
            self.until=self.ms+1100
        return float(score.item())

def pcm(x):
    return np.clip(np.rint(x*32768),-32768,32767).astype('<i2').astype(np.float32)/32768

def replay(worker,model,mic,ref):
    assert len(mic)==len(ref)
    n=len(mic)//512
    a,b=Speech(model),Speech(model)
    worker.start(n)
    costs=[]
    for i in range(n):
        sl=slice(512*i,512*(i+1))
        m,r=pcm(mic[sl]),pcm(ref[sl])
        start=time.perf_counter_ns()
        clean=worker.push(m,r)
        a.push(clean)
        costs.append((time.perf_counter_ns()-start)/1e6)
        b.push(m)
    return a,b,costs
