import unittest
import numpy as np
from inspect_adc import decode,validate

class CaptureTest(unittest.TestCase):
    def test_channels(self):
        x=np.tile(np.array([[7,-4,30000,1],[9,4,-22222,-1]],'<i2'),(240,1))
        m,r=decode(x.tobytes(),4)
        self.assertEqual(list(m[:2]),[-1,1])
        self.assertEqual(list(r[:2]),[7,9])
        a,b=decode(np.stack([m,r],axis=1).tobytes(),2)
        np.testing.assert_array_equal(a,m)
        np.testing.assert_array_equal(b,r)
    def test_short(self):
        for size in (0,1,1919,1921):
            with self.assertRaises(ValueError):decode(bytes(size),2)
    def test_timing(self):
        m=np.ones(6*24000,'<i2')*400
        r=m.copy()
        q=dict(micPeak=400,refPeak=400)
        validate(q,m,r,[1000,3500])
        for bad in ([10,3000],[900,1000],[1000,5200]):
            with self.assertRaises(ValueError):validate(q,m,r,bad)
        r[24000:30000]=0
        with self.assertRaisesRegex(ValueError,'overlap'):validate(q,m,r,[1000,3500])
if __name__=='__main__':unittest.main()
