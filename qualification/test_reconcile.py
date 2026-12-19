import unittest
from reconcile import check, load, unique


class Reconciliation(unittest.TestCase):
    def test_delivery(self):
        self.assertEqual(check(load()), 23)

    def test_reject_inconsistent_exports(self):
        edits = [
            (('sessions','profile-0','lines',1,'request'), 'profile-0/1'),
            (('sessions','profile-1','lines',0,'cached'), 100000),
            (('sessions','turn','lines',0,'audioIn'), 20),
            (('sessions','turn','lines',0,'usd'), 0),
            (('sessions','digital','lines',0,'paused'), 12),
            (('sessions','digital','execution'), 'unknown'),
            (('sessions','speech-2','accountedMicroUSD'), 238),
            (('estimatedUSD','feature','profile'), 0),
            (('qualificationAvailableAfterHolds',), 10),
            (('gatewayAvailableAfterHolds',), 10),
            (('nominalRemainder',), 20),
        ]
        for path, replacement in edits:
            with self.subTest(path=path):
                data = current = load()
                for key in path[:-1]:
                    current = current[key]
                current[path[-1]] = replacement
                with self.assertRaises(ValueError):
                    check(data)

    def test_repeated_key(self):
        with self.assertRaises(ValueError):
            unique([('session', 1), ('session', 2)])


if __name__ == '__main__':
    unittest.main()
