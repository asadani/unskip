from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

import unskip


class ReminderTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.now = datetime(2026, 12, 31, 18)
        with closing(unskip.connect(self.folder)) as db, db:
            db.execute("INSERT INTO plans VALUES (1, 'fictional-private-goal', '18:00')")

    def test_concurrent_claims_and_rollover(self):
        def attempt(stamp):
            with closing(unskip.connect(self.folder)) as db:
                return unskip.claim(db, self.now, stamp)

        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(attempt, [1, 2]))
        self.assertEqual(results.count((1, 'fictional-private-goal')), 1)
        with closing(unskip.connect(self.folder)) as db:
            self.assertIsNone(unskip.claim(db, self.now + timedelta(hours=23)))
            self.assertEqual(unskip.claim(db, self.now + timedelta(days=1))[0], 1)

    def test_same_signal_cannot_trigger_second_plan(self):
        with closing(unskip.connect(self.folder)) as db:
            with db:
                db.execute("INSERT INTO plans VALUES (2, 'another goal', '18:00')")
            self.assertEqual(unskip.claim(db, self.now, 1)[0], 1)
            self.assertIsNone(unskip.claim(db, self.now, 1))
            self.assertEqual(unskip.claim(db, self.now, 2)[0], 2)

    def test_hook_is_silent(self):
        hook = Path(unskip.__file__).with_name("turn-ended.sh")
        for folder in (self.folder, self.folder / "missing"):
            result = subprocess.run(
                ["/bin/sh", str(hook)], input=b'{"last_assistant_message":"private-task"}',
                env=dict(os.environ, UNSKIP_HOME=str(folder)), capture_output=True, timeout=3
            )
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"", b""))
        self.assertEqual((self.folder / "turn-ended").read_bytes(), b"")
        self.assertFalse((self.folder / "missing").exists())
