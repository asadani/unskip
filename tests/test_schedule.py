from contextlib import closing, redirect_stdout
from datetime import date, datetime
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import unskip
from unskip_rules import activate, assess, save_goals
from unskip_schedule import normalize, planning_year
from unskip_web import render


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        home = TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.db = unskip.connect(Path(home.name))
        self.addCleanup(self.db.close)

    def test_year_boundary_and_missed_clock(self):
        self.assertEqual(planning_year(date(2026, 12, 27)), 2027)
        self.assertEqual(planning_year(date(2027, 1, 1)), 2027)
        self.assertEqual(planning_year(date(2027, 7, 1)), 2027)
        first, _, _ = normalize("14:00", now=datetime(2026, 12, 31, 18))
        self.assertEqual(first, "2027-01-01")

    def test_weekly_book_start(self):
        save_goals(self.db, ["Write a book"])
        activate(self.db, 1, "", "Outline a chapter", "One idea", "21:00", "2099-07-01", "mon")
        self.assertIsNone(unskip.claim(self.db, datetime(2099, 6, 29, 22)))
        self.assertIsNone(unskip.claim(self.db, datetime(2099, 7, 1, 22)))
        self.assertIsNone(unskip.claim(self.db, datetime(2099, 7, 6, 20)))
        self.assertEqual(unskip.claim(self.db, datetime(2099, 7, 6, 21))[0], 1)
        self.assertIsNone(unskip.claim(self.db, datetime(2099, 7, 7, 21)))

    def test_quiet_tracking_and_calendar_count(self):
        render(self.db, {"stage":"list", "goals":"Gym"})
        result = render(self.db, {"stage":"activate", "key":"1", "action":"Visit gym",
                                  "annual":"200", "begins":"2099-01-01"})
        self.assertIn("Saved without reminders", result)
        self.assertIsNone(unskip.claim(self.db, datetime(2099, 7, 6, 21)))
        with self.db:
            self.db.executemany("INSERT INTO days VALUES (1,?,?)",
                                [("2098-12-31","done"), ("2099-01-03","done"), ("2099-02-01","partial")])
        output = StringIO()
        with redirect_stdout(output):
            unskip.review(self.db, date(2099, 7, 6))
        self.assertIn("1/200 completed days", output.getvalue())
        self.assertIn("0 skipped", output.getvalue())

    def test_old_plan_and_old_database(self):
        with self.db:
            self.db.execute("DROP TABLE schedules")
            self.db.execute("INSERT INTO plans VALUES (1,'Original plan','07:00')")
        with closing(unskip.connect(Path(self.db.execute('PRAGMA database_list').fetchone()[2]).parent)) as db:
            self.assertEqual(unskip.claim(db, datetime(2027, 1, 1, 7)), (1, "Original plan"))

    def test_talk_and_step_context(self):
        save_goals(self.db, ["Give a TED talk", "10k steps each day"])
        for key, phrase in [(1,"TEDx"), (2,"errands")]:
            _, notes = assess(self.db, key, "", "Try it", "Short version", "")
            self.assertIn(phrase, " ".join(notes))
