from pathlib import Path
import tempfile
import unittest
import sqlite3
import time
from allowance import allowance, initialize
from gateway_trial import begin, settle


def state(balance=10, entries=()):
    return dict(budget=dict(limitUSD=10, remainingUSD=balance, entries=list(entries)))


class GatewayTrial(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/'usage.sqlite'
        initialize(self.path)
        self.prior = allowance(self.path, 'prior', 1000)
        self.deadline = time.time()+3600
        self.row = dict(id='test',feature='live',execution='dpl_test',reserved=600000,
                        charge=50000,status='settled',lines=[dict(requestId='test/1',
                        model='gpt-live-1.1',connection=1,seconds=60,reportedSeconds=60,paused=0,final=True,usd=.05)])

    def start(self, name='test', before=None, after=None):
        begin(self.path,name,'dpl_test',before or state(),after or state(),self.deadline)

    def test_serial_and_duplicate(self):
        self.start()
        with self.assertRaises(ValueError):
            self.start('another')
        result=settle(self.path,'test',state(9.95,[self.row]),True)
        self.assertEqual(result['charge'],50000)
        with self.assertRaises(sqlite3.IntegrityError):
            self.start(before=state(9.95,[self.row]),after=state(9.95,[self.row]))
        self.assertEqual(allowance(self.path), self.prior)

    def test_exhausted_stale_and_late(self):
        with self.assertRaises(ValueError):
            self.start(before=state(.599999), after=state(.599999))
        with self.assertRaises(ValueError):
            self.start(after=state(9))
        self.deadline = time.time()+60
        with self.assertRaises(ValueError):
            self.start()

    def test_require_charge_and_snapshot(self):
        self.start()
        for case in [state(),state(9.9,[self.row]),state(9.95,[dict(self.row,execution='other')]),
                     state(9.95,[dict(self.row,status='held')]),state(9.95,[dict(self.row,feature='turn')])]:
            with self.assertRaises(ValueError):
                settle(self.path,'test',case,True)
        with self.assertRaises(ValueError):
            self.start('another')

    def test_bounded_recovery(self):
        self.start()
        mini=dict(requestId='test/2',model='gpt-realtime-2.1-mini',feature='recovery',final=True,
                  textIn=100,audioIn=0,textOut=0,audioOut=10,cachedText=0,cachedAudio=0,
                  input=100,output=10,cached=0,usd=.00026)
        def trial(**changes):
            return state(9.94974,[dict(self.row,lines=self.row['lines']+[dict(mini,**changes)],charge=50260)])
        for bad in [trial(feature='other'),trial(final=False),trial(audioIn=1),trial(usd=0)]:
            with self.assertRaises(ValueError):
                settle(self.path,'test',bad,True)
        self.assertEqual(settle(self.path,'test',trial(),True)['charge'],50260)

    def test_profile_budget_and_tariff(self):
        with self.assertRaises(ValueError):
            begin(self.path,'test','dpl_test',state(.99),state(.99),self.deadline,'profile')
        begin(self.path,'test','dpl_test',state(),state(),self.deadline,'profile')
        line=dict(requestId='save/1',model='gpt-6-luna',input=200,cached=0,write=0,output=20,usd=.00003)
        row=dict(self.row,id='save',feature='profile',reserved=1000000,charge=30,lines=[line])
        for bad in [dict(row,reserved=600000),dict(row,feature='live'),
                    dict(row,lines=[dict(line,input=300)])]:
            with self.assertRaises(ValueError):
                settle(self.path,'test',state(9.99997,[bad]),True)
        self.assertEqual(settle(self.path,'test',state(9.99997,[row]),True)['charge'],30)

    def test_preflight_only(self):
        self.start()
        self.assertEqual(settle(self.path,'test',state(),False)['charge'],0)


if __name__ == '__main__':
    unittest.main()
