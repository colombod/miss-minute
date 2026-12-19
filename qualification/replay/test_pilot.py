"""Synthetic capture only. A speaker event must never shorten the user's turn."""
import unittest
import numpy as np
from pilot_call import Pilot,record,N


class PilotTest(unittest.TestCase):
    def test_second_mute_at_1429(self):
        for extra_cut in (False,True):
            meter=Pilot()
            frame=np.zeros(1,record)
            frame['mic']=1
            for i in range(N):
                frame['ms']=(i+1)*20
                frame['low']=i in (1200,1429)
                frame['cuts']=int(i>=1210)+int(extra_cut and i>=1440)
                self.assertFalse(meter.stop_due)
                meter.accept(i+1,frame.tobytes())
            self.assertTrue(meter.stop_due)
            cuts=1+int(extra_cut)
            meta=dict(FDSCOPE=[N,0,cuts],FDLOSS=[0,0,0],GAPS=[0,0,cuts],
                      LINK=[0,N,N-4],FDAFE=[1,0,1],CLOCK=[N,40000,0],
                      LIVELOW=[cuts,24000,28580 if extra_cut else 0])
            self.assertEqual(meter.end(meta),24000)
            self.assertEqual(meter.diagnostics['muteEdgesMs'],[24000,28580])
            self.assertEqual(meter.diagnostics['cuts'],cuts)
            self.assertTrue(meter.diagnostics['reviewRequired'])
            with self.assertRaises(ValueError):
                meter.end(meta|dict(FDLOSS=[0,1,0]))


if __name__=='__main__':unittest.main()
