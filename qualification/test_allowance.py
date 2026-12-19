import concurrent.futures
from pathlib import Path
from contextlib import closing
import sqlite3
import tempfile
import unittest

from allowance import allowance, initialize


class AllowanceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Path(temp.name) / 'campaign.sqlite'
        initialize(self.db)

    def test_persistence(self):
        self.assertRaises(FileExistsError, initialize, self.db)
        self.assertRaises(FileNotFoundError, allowance, self.db.with_suffix('.other'))
        self.assertRaises(ValueError, allowance, self.db, 'zero', 0)
        self.assertRaises(ValueError, allowance, self.db, 'bad', -1)
        self.assertRaises(ValueError, allowance, self.db, 'bad', 1.1)
        allowance(self.db, 'test', 60)
        self.assertRaises(sqlite3.IntegrityError, allowance, self.db, 'test', 60)
        self.assertEqual(allowance(self.db)['remainingCents'], 940)
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("insert into holds values('invalid', -10, 0)")
        self.assertRaises(ValueError, allowance, self.db, 'more', 20)

    def test_exact_limit_under_contention(self):
        def attempt(i):
            try:
                allowance(self.db, 'run-'+str(i), 100)
                return True
            except ValueError:
                return False
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(attempt, range(16))), 10)
        self.assertEqual(allowance(self.db)['remainingCents'], 0)
        self.assertRaises(ValueError, allowance, self.db, 'excess', 1)


if __name__ == '__main__':
    unittest.main()
