"""Echo control for 24 kHz mono. No recordings or transcripts leave this filter."""
from livekit import rtc
import numpy as np

def energy(a):
    x=a.astype(np.float32)
    return float(np.sqrt(np.mean(x*x)))

class Echo:
    def __init__(self):
        self.apm=rtc.AudioProcessingModule(echo_cancellation=True,noise_suppression=True,high_pass_filter=True)
        self.apm.set_stream_delay_ms(60)
        self.tail=0
        self.loud=0
        self.frames=self.active=self.rejected=0
        self.guard=0
    def frame(self,raw,reference):
        clean=bytearray()
        for start in (0,480):
            far=rtc.AudioFrame(reference[start:start+480],24000,1,240)
            near=rtc.AudioFrame(raw[start:start+480],24000,1,240)
            self.apm.process_reverse_stream(far)
            self.apm.process_stream(near)
            clean.extend(near.data.cast('B'))
        self.frames+=1
        if energy(np.frombuffer(reference,dtype='<i2'))>20:
            if not self.tail:self.guard=7
            self.tail=12
        if self.tail:
            self.active+=1
            self.tail-=1
            # Suppress first reflections before the adaptive filter converges.
            # Reopen as soon as sustained near-end speech survives cancellation.
            before=energy(np.frombuffer(raw,dtype='<i2'))
            after=energy(np.frombuffer(clean,dtype='<i2'))
            self.loud=self.loud+1 if after>max(50,before*.11) else 0
            if self.guard>0 or self.loud<2:
                self.guard=max(0,self.guard-1)
                self.rejected+=1
                return bytes(len(raw))
        else:self.loud=0
        return bytes(clean)
    def close(self):
        self.apm=None
        if self.active:print('Echo filter gated',self.rejected,'of',self.active,'playback frames.',flush=True)
