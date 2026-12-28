from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta
import os
from pathlib import Path
import subprocess
import sys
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

    def cli(self, *args, answers=""):
        return subprocess.run(
            [sys.executable, unskip.__file__, *args], input=answers, text=True,
            env=dict(os.environ, UNSKIP_HOME=str(self.folder)),
            capture_output=True, check=True, timeout=5
        ).stdout

    def test_future_plan_blocks_early_outcomes(self):
        self.cli("plan", "--confirm", answers='{"goal":"Learn","action":"Read one page","begins":"2999-01-01"}')
        self.assertIn("upcoming", self.cli("status"))
        for command in ("done", "partial", "skip", "undo"):
            with self.assertRaises(subprocess.CalledProcessError) as error:
                self.cli(command, "2")
            self.assertIn("Tracking starts on 2999-01-01", error.exception.stderr)
        self.assertNotIn("completed", self.cli("review", "2"))

    def test_backfill_and_clock_change_preserve_tracking_start(self):
        yesterday = (datetime.now().date() - timedelta(days=1)).isoformat()
        self.cli("plan", "--confirm", answers='{"goal":"Learn","action":"Read one page","begins":"'
                 + yesterday + '","annual":"52"}')
        self.cli("schedule", "2", "--at", "00:00")
        self.assertIn(yesterday, self.cli("status"))
        self.cli("done", "2", "--date", yesterday)
        self.assertIn("1 completed", self.cli("review", "2"))
        self.assertEqual(self.cli("hook", answers='{"hook_event_name":"Stop","agent_id":"child"}'), "")
        self.cli("schedule", "2", "--quiet")
        self.assertIn(yesterday, self.cli("status"))

    def test_quotes_without_plans(self):
        first = self.cli("quote")
        self.assertEqual(first.strip(), "“Step by step the ladder is climbed.”")
        self.assertNotEqual(first, self.cli("quote"))
        self.assertNotIn("Preston", self.cli("quote", "humour"))

    def test_saved_list_and_confirmation(self):
        self.cli("init", answers="Read books\nWalk\n\n1\n\nRead daily\nOne page\n18:00 from today\nn\n")
        self.assertNotIn("Read daily", self.cli("status"))
        output = self.cli("init", answers="\n1\nRelax\nRead daily\nOne page\n18:00 from today\ny\n")
        self.assertIn("already have", output)
        self.assertIn("Read daily", self.cli("status"))
        self.assertIn("Walk", self.cli("init", answers="\n\n"))
        summary = self.cli("review", "2")
        self.assertIn("Read daily", summary)
        self.assertNotIn("fictional-private-goal", summary)
        self.assertIn("No matching plans", self.cli("review", "99"))
        self.cli("partial", "2")
        self.assertIn("1 partial", self.cli("review"))
        self.cli("done", "2")
        self.assertIn("1 completed, 0 partial", self.cli("review"))
        self.cli("undo", "2")
        self.assertIn("0 completed, 0 partial", self.cli("review"))

    def test_late_entry_and_invalid_future(self):
        yesterday = datetime.now().date() - timedelta(days=1)
        self.cli("skip", "1", "--date", yesterday.isoformat())
        self.assertIn("1 skipped", self.cli("review"))
        with self.assertRaises(subprocess.CalledProcessError):
            self.cli("done", "1", "--date", "2999-01-01")
