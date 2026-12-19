import copy
import unittest
from gate_a import validate, TICKS

class Gate(unittest.TestCase):
    def setUp(self):
        self.row=dict(telemetry={
            'ROOMELF':'abcde123','ROOMVOL':[65,80],'ROOM':[TICKS],
            'ROOMEND':[TICKS,1,0],'FDLOSS':[0,0,0],'FDCPU':[0,0,1],
            'ROOMCLIP':[0,0,0],'FDAFE':[9468,0,832],'FDRUN':[30302,15137,28000],
            'FDLEVEL':[11723,1195,512],'ROOMTIME':[303040,0,0],
            'FDDUCK':[0,0],'ROOMCAUSE':[0,0,0]},
            volume=65,played=15138,span=15138,time=302980,ducks=[],cuts=[],
            mic_rms=1800,ref_mean=200,min_mic=620,min_ref=530)

    def test_complete(self):
        validate(self.row,'abcde123',80)

    def test_failures(self):
        for name,idx,v in [('FDLOSS',0,1),('FDLOSS',1,1),('FDLOSS',2,1),
                           ('ROOMCLIP',0,1),('ROOMCLIP',1,1),('ROOMCLIP',2,1),
                           ('FDAFE',1,1),('FDRUN',1,14999),('ROOMTIME',0,299999),
                           ('ROOMTIME',1,1),('ROOMTIME',2,1),('ROOMEND',1,0),
                           ('ROOMEND',2,1),('FDDUCK',0,1),('ROOMVOL',1,65)]:
            row=copy.deepcopy(self.row)
            row['telemetry'][name][idx]=v
            with self.subTest(name=name,idx=idx), self.assertRaises(RuntimeError):
                validate(row,'abcde123',80)

    def test_missing_signal_or_events(self):
        for k,v in dict(ducks=[236120],cuts=[2000],span=15139,time=299999,
                        min_mic=0,min_ref=0,volume=80).items():
            with self.subTest(k=k), self.assertRaises(RuntimeError):
                validate({**self.row,k:v},'abcde123',80)
