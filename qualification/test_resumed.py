from copy import deepcopy
import json
import unittest
from resumed import RESULT, audit, verify


class Resumed(unittest.TestCase):
    def setUp(self):
        self.trials = json.loads(RESULT.read_text())['trials']

    def test_delivery(self):
        self.assertEqual(verify()['requests'],23+sum(len(s['lines']) for s in self.trials))

    def test_tampering(self):
        for path, replacement in [
            (('beforeMicroUSD',),10000000), (('name',),'turn'), (('execution',),'wrong'),
            (('charge',),87500), (('remainingMicroUSD',),0), (('reservedMicroUSD',),0),
            (('lines',0,'usd'),0), (('lines',0,'connection'),2),
            (('lines',0,'request'),'mic1/2'), (('lines',0,'final'),False)]:
            with self.subTest(path=path):
                data = deepcopy(self.trials)
                current = data[0]
                for key in path[:-1]:
                    current = current[key]
                current[path[-1]] = replacement
                with self.assertRaises(ValueError):
                    audit(data)

    def test_sequential_binary64_rounding(self):
        data = deepcopy(self.trials)
        row = next(s for s in data if s['name']=='mic3')
        self.assertEqual(row['charge'],80001)
        row['charge'] = 80000
        row['remainingMicroUSD'] += 1
        with self.assertRaisesRegex(ValueError, 'settlement'):
            audit(data)

    def test_no_repeat(self):
        with self.assertRaises(ValueError):
            audit(self.trials+self.trials)


if __name__=='__main__':
    unittest.main()
