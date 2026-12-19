import unittest
from gate_b import check

class GateB(unittest.TestCase):
    def setUp(self):
        ticks=5550
        self.row=dict(telemetry={
            'ROOMELF':'abcde123','ROOMVOL':[80,80],'ROOM':[ticks],
            'ROOMEND':[ticks,1,20],'FDLOSS':[0,0,0],'FDCPU':[0,0,1],
            'ROOMCLIP':[0,0,0],'FDAFE':[3468,0,832],'FDRUN':[11102,2700,28000],
            'FDLEVEL':[11723,1195,512],'ROOMTIME':[111040,0,0],
            'FDDUCK':[20,161]},noise=False,played=2850,
            ducks=[],cuts=[],windows=[],mic_rms=1800,ref_mean=200)
        for i in range(20):
            at=3000+i*5400
            self.row['ducks'].append(at+320)
            self.row['cuts'].append(at+600)
            self.row['windows'].append(dict(at=at,onset=at+200,duck=120,cut=400,low=160,
                                            confidence=25,before=80,rebound=False))

    def test_one_late_allowed(self):
        self.row['windows'][0]['low']=310
        check(self.row,'abcde123')
        self.row['windows'][1]['low']=301
        with self.assertRaises(RuntimeError):check(self.row,'abcde123')

    def test_incomplete_or_unverified(self):
        for k,v in dict(confidence=9,before=0,duck=None,cut=None,rebound=True).items():
            with self.subTest(k=k), self.assertRaises(RuntimeError):
                self.row['windows'][0][k]=v
                check(self.row,'abcde123')
            self.setUp()

    def test_noise(self):
        r=self.row
        r.update(noise=True,windows=r['windows'][:3],ducks=[],cuts=[])
        r['telemetry'].update(ROOMEND=[960,1,0],FDDUCK=[0,0])
        for t in r['windows']:
            t.update(duck=None,cut=None,low=None)
        check(r,'abcde123')
        r['ducks']=[3200]
        r['telemetry']['FDDUCK']=[1,161]
        with self.assertRaises(RuntimeError):check(r,'abcde123')

    def test_strict_endpoint_latency(self):
        from endpoint_latency import verify
        from stop_evidence import reference_stop
        with self.assertRaises(RuntimeError):verify(self.row,'abcde123')
        for w in self.row['windows']:
            at=w['onset']
            low=at+w['low']
            w['stopEvidence']=reference_stop([80]*(low//10)+[0]*80,at,at+w['duck'],at+w['cut'])
        verify(self.row,'abcde123')
        for late in [None,300,301]:
            self.row['windows'][5]['low']=late
            with self.assertRaises(RuntimeError):verify(self.row,'abcde123')
