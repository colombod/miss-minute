"""One ordered session per process. No networking or credential handling.

Each message starts with a 32-bit little-endian capture counter, followed
by 320 mono int16 samples from the microphone and 320 from the reference.
The all-ones sequence alone resets the stream for a new conversation.
"""
import sys,subprocess,struct
from signal_io import D
from stream import factory,Speech
import numpy as np
from scipy.signal import firwin,lfilter

class Front:
    def __init__(self):
        self.model=factory()
        self.engine=subprocess.Popen([D/'jdk/Contents/Home/bin/java',f'-Dorg.bytedeco.javacpp.cachedir={D.resolve()}/native',
                       '-cp',f'{D}:{D}/*','Online',D],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        self.taps=3*firwin(61,.30)
        self.reset()
    def reset(self):
        self.engine.stdin.write(b'\0')
        self.engine.stdin.flush()
        self.gate=Speech(self.model)
        self.pending=np.empty((2,0),dtype='f')
        self.history=np.zeros(60)
        self.audio=np.zeros(64,'f')
        self.speech=np.empty(0,'f')
        self.seq=0
    def close(self):
        self.engine.stdin.close()
        if self.engine.wait(timeout=10):raise RuntimeError('neural worker failed')
    def push(self,seq,raw):
        if seq!=self.seq or len(raw)!=1280:raise ValueError('bad capture sequence or frame size')
        self.seq+=1
        data=np.frombuffer(raw,'<i2').reshape(2,320).astype('f')/32768
        self.pending=np.concatenate((self.pending,data),axis=1)
        n=self.pending.shape[1]//128
        x=self.pending[:,:128*n].reshape(2,n,128).transpose(1,0,2)
        self.pending=self.pending[:,128*n:].copy()
        self.engine.stdin.write(bytes([n])+x.astype('<f4').tobytes());self.engine.stdin.flush()
        cleaned=np.frombuffer(self.engine.stdout.read(n*512),'<f4')
        if len(cleaned)!=128*n or not np.isfinite(cleaned).all():raise RuntimeError('invalid clean stream')
        self.speech=np.concatenate((self.speech,cleaned))
        trigger=0
        if len(self.speech)>=512:
            self.gate.push(self.speech[:512])
            self.speech=self.speech[512:].copy()
            if self.gate.events and self.gate.events[-1]==self.gate.ms:trigger=self.gate.ms
        self.audio=np.concatenate((self.audio,cleaned))
        buf=np.zeros(960)
        buf[::3]=self.audio[:320]
        self.audio=self.audio[320:].copy()
        y,self.history=lfilter(self.taps,[1.],buf,zi=self.history)
        # Preserve provider-format level after liveConversation's fixed gain.
        pcm=np.clip(np.rint(y[::2]*(32768/11)),-2978,2978).astype('<i2')
        return struct.pack('<II',seq,trigger)+pcm.tobytes()
def main():
    e=Front()
    src=sys.stdin.buffer
    out=sys.stdout.buffer
    try:
        # Warm the interpreter on silence only and clear every channel.
        for i in range(8):e.push(i,bytes(1280))
        e.reset()
        out.write(b'READY');out.flush()
        while header:=src.read(4):
            seq,=struct.unpack('<I',header)
            if seq==0xffffffff:
                e.reset()
                continue
            out.write(e.push(seq,src.read(1280)));out.flush()
    finally:e.close()
if __name__=='__main__':main()
