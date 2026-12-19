import unittest
from stop_evidence import reference_stop,strict_stop,strict_session

class StopEvidence(unittest.TestCase):
    def result(self,values,onset=400,duck=600,cut=900):
        return reference_stop(values,onset,duck,cut)
    def test_valid(self):
        e=self.result([100]*63+[1]*37)
        self.assertEqual(e['transition'],630)
        self.assertTrue(strict_stop(dict(stopEvidence=e,onset=400,low=230)))
    def test_natural_gap_before_command(self):
        for i in (42,49,59):
            self.assertEqual(self.result([100]*i+[0]*80)['status'],'already quiet before mute')
    def test_onset_missing(self):
        a=[100]*60+[0]*60
        a[40]=0
        self.assertEqual(self.result(a)['status'],'no drive at onset')
    def test_rebound(self):
        self.assertEqual(self.result([100]*60+[1]*15+[100]*30)['status'],'rebound')
    def test_incomplete(self):
        for x in ([100]*60+[1]*9,[100]*20,[100]*100,[float('nan')]*100):
            self.assertIsNone(self.result(x)['upper'])
    def test_missing_or_unordered(self):
        for d,c in [(None,900),(600,None),(350,900),(600,500),(601,900)]:
            self.assertIsNone(self.result([100]*60+[0]*60,duck=d,cut=c)['upper'])
    def test_conservative_bound(self):
        e=self.result([100]*69+[0]*60)
        self.assertEqual(e['upper'],300)
        self.assertFalse(strict_stop(dict(stopEvidence=e,onset=400,low=290)))
        self.assertFalse(strict_stop(dict(onset=400,low=220)))
    def test_fractional_onset(self):
        e=self.result([100]*69+[0]*60,onset=400.125)
        self.assertTrue(strict_stop(dict(stopEvidence=e,onset=400.125,low=289.875)))
    def test_wireless_session(self):
        e=self.result([100]*63+[1]*37)
        w=dict(stopEvidence=e,onset=400,low=230)
        for mode in ('control','speech','session','resume'):
            n=20 if mode=='speech' else 2
            row=dict(mode=mode,windows=[w]*n,external=[w]*8,ducks=[600]*n)
            self.assertTrue(strict_session(row))
            self.assertFalse(strict_session({**row,'ducks':[640]*n}))
            self.assertFalse(strict_session({**row,'windows':[],'external':[]}))
            self.assertFalse(strict_session({**row,'ducks':[600]}))
if __name__=='__main__':unittest.main()
