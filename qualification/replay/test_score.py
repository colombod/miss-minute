"""Public scoring regressions with synthetic envelopes, no private samples."""
import unittest
import numpy as np
from score import measure,score_pair
from launch import mic_onset

class Stops(unittest.TestCase):
    def setUp(self):
        self.rows=[]
        rng=np.random.default_rng(42)
        for key,launch in [(65,800),(414,6800)]:
            source=rng.uniform(200,600,900)
            onset=launch+100
            actual=source*.38
            actual[(onset+200)//10:]=1
            self.rows.append(dict(key=key,source=source,control=source*.4,actual=actual,
                onset=onset,confidence=30,mutes=[onset+200],cuts=[onset+340],
                sameOwner=True,sequenceMatched=True))
        self.meta=dict(elapsedMs=51000,launches=[2,5],mutes=2,cuts=2,controlMutes=0,
                       loss=0,gaps=0,micContinuous=True,endOK=True)

    def test_matched_pair(self):
        self.assertEqual(score_pair(self.rows,self.meta),[220,220])

    def test_exact_300_is_not_a_pass(self):
        for r in self.rows:
            when=r['onset']+280
            r['actual']=r['source']*.38
            r['actual'][when//10:]=0
            r['mutes']=[when]
            with self.assertRaisesRegex(ValueError,'late'):
                measure(r['source'],r['control'],r['actual'],r['onset']-100,
                        r['onset'],30,r['mutes'],r['cuts'],True)

    def test_natural_ending_even_when_mute_coincides(self):
        for row in self.rows:
            row['control'][row['mutes'][0]//10:]=1
        with self.assertRaisesRegex(ValueError,'guard'):
            score_pair(self.rows,self.meta)

    def test_unqualified_controls(self):
        for delta in [dict(elapsedMs=60001),dict(controlMutes=1),dict(mutes=3),
                      dict(loss=1),dict(gaps=1),dict(micContinuous=False),dict(endOK=False)]:
            with self.assertRaises(ValueError):score_pair(self.rows,self.meta|delta)
        for delta in [dict(sameOwner=False),dict(sequenceMatched=False),dict(confidence=0),
                      dict(control=np.zeros(900)),dict(actual=np.zeros(900))]:
            with self.assertRaises(ValueError):score_pair([self.rows[0]|delta,self.rows[1]],self.meta)

    def test_ambiguous_mic(self):
        q=np.random.default_rng(2).normal(size=1024)
        with self.assertRaisesRegex(ValueError,'ambiguous onset'):mic_onset(np.tile(q,3),q)

    def test_early_fall_or_rebound(self):
        r=self.rows[0]
        for x in [np.roll(r['actual'],-3),r['actual'].copy()]:
            if x[109]>20:x[122]=100
            with self.assertRaises(ValueError):score_pair([r|dict(actual=x),self.rows[1]],self.meta)

if __name__=='__main__':unittest.main()
