import unittest
from mic_timing import overlap_latency

class AcousticStop(unittest.TestCase):
    def test_overlap_includes_acoustic_delay_and_frame_uncertainty(self):
        self.assertEqual(overlap_latency(1600,40,[(840,1640)],[(1200,1750)],[(1240,1680)]),(380,460))

    def test_no_credit_for_pauses_noise_or_ambiguous_starts(self):
        speech=[(1200,1700)]
        for far in [[],[(800,1580)],[(800,1300),(1400,1640)],[(1400,1640)]]:
            self.assertIsNone(overlap_latency(1600,40,far,speech,speech))
        for other in [[],[(1300,1550),(1560,1700)],[(1360,1670)],[(800,950)]]:
            self.assertIsNone(overlap_latency(1600,40,[(800,1640)],speech,other))

    def test_interrupted_windows_are_sorted_without_inventing_a_cut_at_the_gap(self):
        from mic_timing import FRAME, windows_from_trace
        import numpy as np
        samples=np.zeros(6,dtype=FRAME)
        samples['tick']=[120,80,100,59000,59040,59020]
        samples['cuts']=[1,0,0,1,2,1]
        windows=windows_from_trace(samples.tobytes())
        self.assertEqual([w['tick'].tolist() for w in windows],[[80,100,120],[59000,59020,59040]])
        self.assertEqual([w['cuts'].tolist() for w in windows],[[0,0,1],[1,1,2]])
