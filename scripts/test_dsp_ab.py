"""Serial protocol, timing boundaries and voice preservation scoring."""
import io,unittest,zlib
from unittest.mock import patch
import numpy as np
from dsp_ab import run,score,summary,plan

class TestDSP(unittest.TestCase):
    def test_separation(self):
        track=np.zeros((240000,2))
        track[72000:76800,1]=500
        track[130000:135000,1]=800
        track[163200:168000,1]=300
        (a,_),(b,_)=plan(track,np.zeros(51339),np.zeros(32659))
        self.assertGreaterEqual(b-a,51339+36000)
        with self.assertRaises(RuntimeError):plan(track[:140000],np.zeros(51339),np.zeros(32659))

    def test_accounting(self):
        rows=np.array([[10,2,3,4,5,6,20,30,1,1]]*100,dtype='<u4')
        self.assertEqual(summary(rows)['service'],[20]*4)
        for col in range(8):
            broken=rows.copy()
            broken[3,col]+=1
            with self.assertRaises(RuntimeError):summary(broken)

    def test_projection(self):
        source=np.random.default_rng(42).standard_normal(24000)
        y=np.zeros(60000)
        y[2400:26400]=source*2
        metrics=score(y,np.zeros(125,dtype='u1'),0,source)
        self.assertEqual(metrics,dict(projection=2.,similarity=1.,lag_ms=100.,vad_ms=None))

    @patch('dsp_ab.playback',return_value=True)
    def test_pair(self,_):
        def wire(mode,wrong=False):
            rows=np.array([[10,2,3,4,5,6,20,30,1,1]]*100,dtype='<u4').tobytes()
            audio=bytes(96000)
            raw=(b'MMA1 TEST 00000000\nMMA1 FDPROFILE %d 4 96\n'%mode+
                 b'MMA1 FDCPU 0 0 1\nMMA1 FDLOSS 0 0 0\nMMA1 FDAFE 61 0 832\nMMA1 FDRUN 200 99 20\n'+
                 b'MMA1 FDSTAGES 4000 %08x\n'%(zlib.crc32(rows)^int(wrong))+rows+
                 b'MMA1 FDEVENTS 100\n'+bytes(100)+
                 b'MMA1 FDRESULT 96000 %08x\n'%zlib.crc32(audio)+audio)
            class Fake(io.BytesIO):
                def write(self,b):pass
            return Fake(raw)
        x=np.zeros((48000,2),dtype='<i2')
        a=run(wire(1),'FDAGGR',x)[0]
        b=run(wire(0),'FDNORMAL',x)[0]
        self.assertEqual(a['input_sha256'],b['input_sha256'])
        for invalid in [wire(0),wire(1,True)]:
            with self.assertRaises(RuntimeError):run(invalid,'FDAGGR',x)

if __name__=='__main__':unittest.main()
