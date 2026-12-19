"""Private, one-shot side channel between the simulated ADC and local provider."""
from pathlib import Path
import ctypes as ct
import struct,sys,subprocess
import numpy as np
P=Path('.private/paired-intent')
sys.path.insert(0,'experiments/neural-overlap')
from online import Front
from signal_io import sha
SIDE=P/'dialogue-local.bin'
class LocalMeter:
    def __init__(self):
        self.target=ct.CDLL(str(P/'local.dylib'))
        self.target.begin_stream()
        self.extract=self.target.extract
        self.extract.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_void_p]
        self.extract.restype=None
        self.values=np.empty(96,'f')
    def push(self,tdm):
        # Both microphone slots carry the same single recorded input.
        r=np.ascontiguousarray(tdm[:,0])
        m=np.ascontiguousarray(tdm[:,1])
        assert tdm.shape==(480,4) and m.dtype==r.dtype==np.dtype('<i2')
        self.extract(m.ctypes.data,r.ctypes.data,1,self.values.ctypes.data)
        return bool(self.target.local_frame(self.values.ctypes.data))
class PacketWriter:
    def __init__(self,src,side):
        self.src,self.side=src,side
        self.seq=0
        self.meter=LocalMeter()
        self.meter.target.local_frame.argtypes=[ct.c_void_p]
        self.meter.target.local_frame.restype=ct.c_bool
    def write(self,data):
        tdm=np.frombuffer(data,'<i2').reshape(480,4)
        onset=self.meter.push(tdm)
        self.side.write(struct.pack('<IB',self.seq,int(onset)))
        self.side.flush()
        self.seq+=1
        self.src.write(data)
    def flush(self):self.src.flush()

def worker():
    # Keep waveform, pre-roll and transport identical. Use only the ADC
    # decision paired with this packet. No label or transcript enters here.
    src,sink=sys.stdin.buffer,sys.stdout.buffer
    front=Front()
    try:
        for i in range(8):front.push(i,bytes(1280))
        front.reset()
        with SIDE.open('rb',buffering=0) as side:
            sink.write(b'READY');sink.flush()
            while header:=src.read(4):
                seq,=struct.unpack('<I',header)
                n,decision=struct.unpack('<IB',side.read(5))
                if n!=seq or decision>1:raise RuntimeError('sensor sequence')
                raw=front.push(seq,src.read(1280))
                sink.write(struct.pack('<II',seq,(seq+1)*20 if decision else 0)+raw[8:])
                sink.flush()
    finally:front.close()

def main():
    import os,json
    from types import SimpleNamespace
    from dialogue import V,ENCODER,run
    from score import cfg,outputs
    src=Path('experiments/paired-intent')
    ev=Path('contracts/evidence/paired-dialogue.json')
    assert not ev.exists()
    prior=json.loads(Path('contracts/evidence/neural-dialogue.json').read_text())
    for k,h in prior['hashes'].items():assert sha(k)==h
    paths=[src/'bridge.py',src/'bridge.sh',src/'frame.cpp',P/'local.dylib']
    clips=[np.fromfile(V/f'ask{k}.pcm','<i2') for k in range(1,8)]
    env={k:os.environ[k] for k in ['PATH','HOME','PYTHONPATH'] if k in os.environ}
    env['FRONT_PYTHON']=str(src/'bridge.sh')
    with SIDE.open('xb') as side,subprocess.Popen([ENCODER,'--pipe'],stdin=-1,stdout=-1) as proc, \
         subprocess.Popen(['node','experiments/neural-overlap/dialogue.mjs'],stdin=-1,stdout=-1,env=env) as host:
        enc=SimpleNamespace(stdin=PacketWriter(proc.stdin,side),stdout=proc.stdout)
        assert host.stdout.readline()==b'READY\n'
        report,shadow,ref=run(host,enc,clips)
        for obj in [host,proc]:
            obj.stdin.close()
            assert obj.wait(timeout=10)==0
    report['controlEvents']=outputs(cfg(),shadow[:,1],shadow[:,0])
    report['hashes']={str(path):sha(path) for path in paths}
    report['render']=list(report['voicedPackets'])
    for s in report['starts']:
        if s['prompt'] not in (2,5):continue
        s['localDelay']=next((t-s['at'] for t in report['decisions'] if s['at']<=t<s['at']+2000),None)
        cut=next((x for x in report['cuts'] if s['at']<=x['applied']<s['at']+2000),None)
        if cut:
            s['flushDelay']=cut['applied']-s['at']
            k=cut['applied']*24
            s['activeAtFlush']=bool(np.max(np.abs(ref[k-480:k]))>65)
    with ev.open('x') as out:json.dump(report,out,indent=2);out.write('\n')
    print(report['starts'],report['controlEvents'],report['render'])
if __name__=='__main__':
    if len(sys.argv)>1:worker()
    else:main()
