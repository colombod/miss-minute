import copy,json,unittest
from gate_a import BASE
from gate_d_check import verify
from replay_gate_d import validate_links

class Contract(unittest.TestCase):
    def test_links(self):
        home=dict(state='aaaaaaaa-0-0',at=100)
        validate_links([home])
        validate_links([dict(state="aaaaaaaa-0-1",at=200)])
        with self.assertRaises(RuntimeError):validate_links([])
        for state,at in [('bbbbbbbb-1-0',200),('aaaaaaaa-1-1',200),('bad-0-0',50),('aaaaaaaa-0-0',0)]:
            with self.assertRaises(RuntimeError):validate_links([dict(state=state,at=at)])
    def setUp(self):
        m=dict(DSTART=[750,123,0],DEND=[1,123],ROOMEND=[750,1,0],ROOMELF='abc',ROOMVOL=[80,80],
               FDLOSS=[0,0,0],FDCPU=[0,0,1],ROOMCLIP=[0,0,0],FDAFE=[468,0,832],FDRUN=[1500,675,26000],
               ROOMTIME=[15000,0,0],FDDUCK=[0,0],DCOUNTS=[750,0,0])
        self.r=dict(telemetry=m,volume=80,mode='ping',boot='7b',rtt=[90,160,300,800],
                    replayed=[],played=675,batches=248,cuts=[],ducks=[],recoveryFrames=0)
        verify(self.r,'abc')
    def test_bad_link(self):
        for k,v in [('FDLOSS',[0,0,1]),('ROOMTIME',[15000,1,3]),('DEND',[1,124]),
                    ('DCOUNTS',[750,0,1]),('FDAFE',[33,0]),('ROOMELF','def')]:
            r=copy.deepcopy(self.r)
            r['telemetry'][k]=v
            with self.subTest(k=k),self.assertRaises(RuntimeError):verify(r,'abc')
        for k,v in [('rtt',[101,160,170,180]),('rtt',[60,201,220,350]),('batches',130),('played',0)]:
            with self.subTest(k=k),self.assertRaises(RuntimeError):verify({**self.r,k:v},'abc')
    def test_repair(self):
        r=self.r
        r.update(mode='drop',recoveryFrames=80,postRepairPlayed=132,duringRepairPlayed=0)
        r['telemetry']['DCOUNTS'][2]=1
        verify(r,'abc')
        for k,v in [('duringRepairPlayed',1),('postRepairPlayed',0),('recoveryFrames',0)]:
            with self.subTest(k=k),self.assertRaises(RuntimeError):verify({**r,k:v},'abc')
