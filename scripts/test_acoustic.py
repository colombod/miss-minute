import contextlib
import io
import unittest
import numpy as np
from acoustic import dtype,report

class Bench(unittest.TestCase):
    def setUp(self):
        rng=np.random.default_rng(42)
        self.rows=np.zeros(420,dtype=dtype)
        self.rows['flags']=4
        self.rows['ref']=100
        self.x=rng.integers(-8000,8001,24000,dtype=np.int16)
        self.rows['mic'][155:205]=self.x[::3].reshape(-1,160)
        self.rows['flags'][165:173]|=2
        self.rows['flags'][173]|=8
        self.rows['ref'][167:260]=0

    def check(self,mode='speech'):
        with contextlib.redirect_stdout(io.StringIO()):
            report(self.rows,[(3000,self.x)],mode)

    def test_independent_onset(self):
        self.check()
        self.rows.fill(0)
        self.assertFalse(self.rows['mic'].any())

    def test_late_reference(self):
        self.rows['ref'][167:190]=100
        with self.assertRaises(RuntimeError):self.check()

    def test_ref_already_quiet(self):
        self.rows['ref'][130:160]=0
        with self.assertRaises(RuntimeError):self.check()

    def test_echo_control_catches_duck(self):
        self.rows['flags'][173]=4
        with self.assertRaises(RuntimeError):self.check('echo')

    def test_missing_ref(self):
        self.rows['ref']=0
        with self.assertRaises(RuntimeError):self.check()

    def test_injected_clock_and_boundaries(self):
        from acoustic import stimuli
        self.rows['ref'][162:]=0
        with contextlib.redirect_stdout(io.StringIO()):
            report(self.rows,[(3000,self.x)],'mix-speech')
        noise=stimuli('mix-noise',3,None)
        self.assertEqual(list(noise),[3000,8400,13800])
        self.assertTrue(all(path is None for x,path in noise.values()))
