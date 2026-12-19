"""Rejection tests on the same aggregates used for qualification."""
from copy import deepcopy
import json
import unittest
from gate_c import BASE, verify
from gate_c_noise import verify as verify_noise

class GateC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder=BASE/'contracts/evidence/gate-c-0.7.10'
        cls.session=json.loads((folder/'session.json').read_text())
        cls.noise=json.loads((folder/'challenge.json').read_text())
        cls.elf=cls.session['telemetry']['ROOMELF']
        verify(cls.session,cls.elf)
        verify_noise(cls.noise,cls.elf)

    def test_lost_input(self):
        failed=json.loads((BASE/'contracts/evidence/gate-c-0.7.10/lost-input.json').read_text())
        self.assertEqual(failed['image'],self.session['image'])
        with self.assertRaisesRegex(RuntimeError,'queue failure'):verify(failed,self.elf)

    def test_bad_session(self):
        for path,value in [
            (('inputs',0),2), (('recognized',4,'confidence'),9),
            (('recognized',1,'epoch'),0), (('external',1,'active'),False),
            (('post50',),False), (('checkpoints',1),0),
            (('words',8,'reference'),.3), (('words',3,'ratio'),.5),
            (('words',3,'key'),'2'), (('cuts',1),99999),
            (('stale',),1), (('late',),0), (('duplicates',),1),
            (('time',),119999), (('telemetry','FDLOSS',0),1),
        ]:
            with self.subTest(path=path), self.assertRaises(RuntimeError):
                r=deepcopy(self.session)
                obj=r
                for k in path[:-1]:obj=obj[k]
                obj[path[-1]]=value
                verify(r,self.elf)

    def test_bad_noise(self):
        for k,v in [('confidence',9),('sha',self.noise['cases'][1]['sha']),
                    ('name','speech'),('offset',1500),('reference',0)]:
            with self.subTest(key=k), self.assertRaises(RuntimeError):
                r=deepcopy(self.noise)
                r['cases'][0][k]=v
                verify_noise(r,self.elf)
        r=deepcopy(self.noise)
        r['ducks']=[3000]
        r['telemetry']['FDDUCK'][0]=1
        with self.assertRaises(RuntimeError):verify_noise(r,self.elf)

    def test_handoff_requires_both_edges_and_a_drained_queue(self):
        from gate_c import verify_handoff
        record=dict(events=[[1,'cut',1],[43,'ready',1],[98,'handoff','handoff drained'],
                            [100,'input',2],[150,'cut',2],[210,'ready',2],
                            [285,'handoff','handoff drained'],[300,'input',5]],
                    recognized=[dict(prefix=25,suffix=25) for _ in range(7)])
        verify_handoff(record)
        for i in [1,4]:
            for part in ['prefix','suffix']:
                missing=deepcopy(record)
                missing['recognized'][i][part]=0
                with self.assertRaises(RuntimeError):verify_handoff(missing)
        record['events'][6][0]=301
        with self.assertRaises(RuntimeError):verify_handoff(record)
