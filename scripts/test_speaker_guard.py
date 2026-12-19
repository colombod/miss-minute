"""Recheck the comparison from numeric evidence. Never opens a device."""
import json
import unittest
from pathlib import Path
from speaker_guard import validate

folder=Path(__file__).resolve().parents[1]/'contracts/evidence/speaker-guard'
def runs(name):
    rows=json.loads((folder/(name+'.json')).read_text())['runs']
    for row in rows:
        assert row['metrics']['FDPROFILE']==[0,4,96]
        assert row['metrics']['FDLOSS']==[0,0,0] and not row['metrics']['FDAFE'][1]
    return rows

class Regression(unittest.TestCase):
    def test_matched_recording(self):
        old,new=runs('baseline'),runs('candidate')
        self.assertEqual(old[0]['ducks_ms'],[940])
        with self.assertRaises(RuntimeError):validate(old)
        validate(new)
        self.assertEqual([x['input_sha256'] for x in new],[x['input_sha256'] for x in old])
        self.assertEqual([x['ducks_ms'] for x in new[2:]],[x['ducks_ms'] for x in old[2:]])
    def test_holdout_exposes_late_response(self):
        rows=runs('holdout')
        self.assertEqual(rows[2]['ducks_ms'][0]-rows[2]['scores'][0]['start_ms'],1720)
        with self.assertRaisesRegex(RuntimeError,'Late reduction'):validate(rows)
    def test_final_acoustic(self):
        for name in ['final-count','final-holdout']:
            rows=runs(name)
            validate(rows)
            self.assertTrue(rows[0]['blocked_ms'])
        # Preserve the failed control even when a fresh capture succeeds.
        late=runs('final-tail-event')
        self.assertEqual([r['ducks_ms'] for r in late[:2]],[[9940],[9360]])
        with self.assertRaisesRegex(RuntimeError,'Unexpected local reduction'):validate(late)
    def test_synthetic(self):
        old,new=runs('before-cold-reset'),runs('synthetic')
        self.assertEqual([r['ducks_ms'] for r in old],[[],[740],[740],[]])
        self.assertEqual([r['input_sha256'] for r in old],[r['input_sha256'] for r in new])
        self.assertEqual([r['ducks_ms'] for r in new],[[],[],[],[]])

if __name__=='__main__':unittest.main()
