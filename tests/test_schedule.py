from contextlib import closing, redirect_stdout
from datetime import date, datetime
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import unskip
from unskip_rules import activate, assess, save_goals
from unskip_schedule import normalize, planning_year, store_schedule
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
        self.assertEqual(first, "2026-12-31")  # The clock only affects delivery.
        for now in (datetime(2026, 12, 27), datetime(2027, 1, 5, 18)):
            self.assertEqual(normalize("14:00", annual="104", now=now)[0], "2027-01-01")
            self.assertEqual(normalize("", "2027-04-01", annual="9", now=now)[0], "2027-04-01")
            self.assertEqual(normalize("", now.date().isoformat(), annual="52", now=now)[0],
                             now.date().isoformat())

    def test_upcoming_and_delayed_start_exclude_early_logs(self):
        save_goals(self.db, ["Practice"])
        activate(self.db, 1, "", "Practice a talk", "One line", "", "2099-04-01", annual="9")
        with self.db:
            self.db.executemany("INSERT INTO days VALUES (1,?, 'done')", [
                ("2099-03-31",), ("2099-04-01",)])
        output = StringIO()
        with redirect_stdout(output):
            unskip.review(self.db, date(2099, 3, 31))
        self.assertIn("Upcoming", output.getvalue())
        self.assertNotIn("completed", output.getvalue())
        output = StringIO()
        with redirect_stdout(output):
            unskip.review(self.db, date(2099, 4, 2))
        self.assertIn("1/9 completed days", output.getvalue())
        self.assertIn("From 2099-04-01: 1 completed", output.getvalue())
        self.assertIsNone(unskip.claim(self.db, datetime(2099, 4, 3)))
        self.assertIsNone(self.db.execute("SELECT * FROM message_history").fetchone())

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
        self.assertIn("upcoming", result)
        self.assertIsNone(unskip.claim(self.db, datetime(2099, 7, 6, 21)))
        with self.db:
            self.db.executemany("INSERT INTO days VALUES (1,?,?)",
                                [("2098-12-31","done"), ("2099-01-03","done"), ("2099-02-01","partial")])
        output = StringIO()
        with redirect_stdout(output):
            unskip.review(self.db, date(2099, 7, 6))
        self.assertIn("1/200 completed days", output.getvalue())
        self.assertIn("0 skipped", output.getvalue())

    def test_quiet_schedule_clears_cached_notice(self):
        now = datetime(2099, 1, 1, 9)
        with self.db:
            self.db.execute("INSERT INTO plans VALUES (1, 'Practice', '08:00')")
        self.assertEqual(unskip.claim(self.db, now, viewer="test"), (1, "Practice"))
        with self.db:
            self.db.execute("UPDATE plans SET start='' WHERE id=1")
            store_schedule(self.db, 1, normalize("", now=now))
        self.assertIsNone(unskip.claim(self.db, now, viewer="test"))

    def test_old_plan_and_old_database(self):
        with self.db:
            self.db.execute("DROP TABLE schedules")
            self.db.execute("INSERT INTO plans VALUES (1,'Original plan','07:00')")
        with closing(unskip.connect(Path(self.db.execute('PRAGMA database_list').fetchone()[2]).parent)) as db:
            self.assertEqual(unskip.claim(db, datetime(2027, 1, 1, 7)), (1, "Original plan"))

    def test_topic_words_do_not_trigger_unrelated_advice(self):
        save_goals(self.db, ["Watch a TED talk", "Learn the first steps of pottery"])
        for key in (1, 2):
            _, notes = assess(self.db, key, "", "Try it", "Short version", "")
            self.assertEqual(notes, [])
