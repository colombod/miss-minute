"""Offline gate accounting. A saved failed attempt must stay a failure."""
import json,unittest
from pathlib import Path
from tail_gate import check,controls,profiles

evidence=Path(__file__).resolve().parents[1]/'contracts/evidence'
class TailGate(unittest.TestCase):
    def test_device_evidence(self):
        for name in ['silent',*profiles]:
            info=json.loads((evidence/'tail-gate'/(name+'.json')).read_text())
            self.assertRegex(info['boot'],r'^MMA1 READY [0-9a-f]{8} 1$')
            check(name,info['runs'])
            if name in profiles:
                self.assertEqual(info['capture']['metrics']['FDLOSS'],[0,0,0])
                self.assertEqual(info['capture']['metrics']['FDAFE'][1],0)
            for row in info['runs']:
                self.assertEqual(row['metrics']['FDCPU'],[0,0,1])
                self.assertEqual(row['metrics']['FDRUN'][0],2*row['frames'])

    def test_end_frame_is_scored(self):
        rows=json.loads((evidence/'speaker-guard/final-tail-event.json').read_text())['runs']
        self.assertEqual(rows[1]['ducks_ms'][0],rows[1]['frames']*20)
        with self.assertRaisesRegex(RuntimeError,'Unexpected local reduction'):check('count',rows)

    def test_require_fault_and_legacy_vote(self):
        rows=[dict(case=k,metrics=dict(FDPROFILE=[0,4,96],FDLOSS=[0]*3,FDAFE=[1,0,832]),frames=500,
                   command='FDTAIL' if k.startswith('fault') else 'FDNORMAL',ducks_ms=[],
                   prior_periodic_ms=[10000],blocked_ms=[10000],periodic_ms=[])
              for k in [*controls,'fault500','fault468']]
        rows[-1].update(frames=468,prior_periodic_ms=[9360],blocked_ms=[9360])
        check('silent',rows)
        for key,value in [('prior_periodic_ms',[]),('blocked_ms',[]),('ducks_ms',[9360]),('command','FDNORMAL')]:
            with self.assertRaises(RuntimeError):check('silent',rows[:-1]+[dict(rows[-1],**{key:value})])

if __name__=='__main__':unittest.main()
