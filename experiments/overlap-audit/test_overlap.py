import unittest
import numpy as np
from overlap import check,select,twins

class Validity(unittest.TestCase):
    def setUp(self):
        self.ref=np.tile([400.,-400.],120000)
        self.clean=np.zeros_like(self.ref)
        self.clip=np.ones(7200)*200
        self.mix=self.clean.copy()
        self.mix[48000:55200]=self.clip
    def test_controls(self):
        self.assertEqual(select(self.ref),[2000,6000])
        twins(self.clean,self.mix,self.ref,[2000],[self.clip])
    def test_each_window_required(self):
        for i in range(6):
            ref=self.ref.copy()
            at=48000+(i-1)*1440
            ref[at:at+1440]=0
            with self.assertRaises(ValueError):check(ref,2000)
    def test_invalid_source(self):
        for x in [self.clean,self.ref*100,self.ref[:-1],self.ref*np.nan]:
            with self.assertRaises(ValueError):check(x,2000)
    def test_pairing(self):
        for x in [self.mix+1,self.mix[:-1],self.clean]:
            with self.assertRaises(ValueError):twins(self.clean,x,self.ref,[2000],[self.clip])
    def test_archive(self):
        ref=np.fromfile('.private/eve-audio/sweep.pcm',dtype='<i2')[29*24000:39*24000]
        for ms in (2000,6400):
            with self.assertRaises(ValueError):check(ref,ms)
        for t in select(ref):check(ref,t)

if __name__=='__main__':unittest.main()
