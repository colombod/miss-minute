"""Simulate delayed speaker reflections and an independent near-end voice."""
import unittest
import numpy as np
from duplex import Echo,energy

class EchoTest(unittest.TestCase):
    def test_double_talk(self):
        time=np.arange(6*24000)/24000.
        pitch=2*np.pi*(230*time+3*np.cos(18*time))
        speaker=2300*(np.sin(pitch)+.8*np.sin(2*pitch)+.7*np.sin(4*pitch))
        speaker*= (.5+.5*np.sin(28*time))*(time>0.5)*(time<5.5)
        # Simultaneous voices of comparable RMS level. Weak, masked speech
        # can still be suppressed. Measure that case separately below.
        phase=2*np.pi*(170*time+4*np.sin(11*time))
        near=850*(np.sin(phase)+.6*np.sin(3*phase)+.8*np.sin(5*phase))
        near*= (.55+.45*np.cos(23*time))*(time>2.5)*(time<4)
        for delay in (42,62,82,102):
            shift=delay*24
            room=.37*np.roll(speaker,shift)+.17*np.roll(speaker,shift+123)-.09*np.roll(speaker,shift+815)
            room=np.tanh(room/2600)*2600
            echo=Echo()
            def pcm(signal,i):return signal[i:i+480].astype('<i2').tobytes()
            frames=[echo.frame(pcm(room+near,i),pcm(speaker,i)) for i in range(0,len(time),480)]
            out=np.frombuffer(b''.join(frames),dtype='<i2')
            echo.close()
            self.assertLess(energy(out[24000:54000]),energy(room[24000:54000])*.1)
            self.assertGreater(energy(out[66000:90000]),energy(near[66000:90000])*.1)

    def test_quiet_speech_with_reflections(self):
        # Real synthesized phrase and assistant speech, when available.
        import live
        src=live.BASE/'.private'
        if not (src/'reply-ask.pcm').exists() or not (src/'live-steer.pcm').exists():
            self.skipTest('Needs private synthetic speech fixtures')
        far=np.fromfile(src/'reply-ask.pcm',dtype='<i2').astype(float)
        near=np.fromfile(src/'live-steer.pcm',dtype='<i2').astype(float)*.05
        speaker=np.r_[np.zeros(24000),far,np.zeros(24000)]
        for delay in (42,62,82,102):
            shift=delay*24
            room=.37*np.roll(speaker,shift)+.17*np.roll(speaker,shift+123)-.09*np.roll(speaker,shift+815)
            room=np.tanh(room/2600)*2600
            start=72000
            room[start:start+len(near)]+=near
            echo=Echo()
            def pcm(signal,i):return signal[i:i+480].astype('<i2').tobytes()
            frames=[echo.frame(pcm(room,i),pcm(speaker,i)) for i in range(0,len(room)-479,480)]
            out=np.frombuffer(b''.join(frames),dtype='<i2')
            echo.close()
            self.assertLess(energy(out[24000:68000]),energy(room[24000:68000])*.1)
            self.assertGreater(energy(out[start:start+len(near)]),energy(near)*.1)

if __name__=='__main__':unittest.main()
