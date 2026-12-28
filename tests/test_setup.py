from datetime import date, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import unskip
from unskip_messages import MESSAGES, REVIEW
from unskip_rules import activate, assess, review_question, save_goals
from unskip_web import render


class SetupTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = unskip.connect(Path(folder.name))
        self.addCleanup(self.db.close)
        self.plan = dict(key="1", action="Read 10 pages", fallback="One page", start="18:00")
        self.goals = dict(stage="list", goals="Read <books>\nWalk")

    def test_review_edit_conflict_and_duplicate_activation(self):
        for _ in range(2):
            self.assertIn("Read &lt;books&gt;", render(self.db, self.goals))
        with self.db:
            self.db.execute("INSERT INTO plans(title,start) VALUES ('Walk','18:00')")
        review = render(self.db, dict(self.plan, stage="review"))
        self.assertIn("already have", review)
        self.assertIn("Read 10 pages", render(self.db, dict(self.plan, stage="edit")))
        self.assertIn("Your plan is active", render(self.db, dict(self.plan, stage="activate")))
        with self.assertRaises(ValueError):
            render(self.db, dict(self.plan, stage="activate"))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM resolutions").fetchone()[0], 2)

    def test_checks_run_even_if_preview_is_skipped(self):
        render(self.db, self.goals)
        for action in ("Read 25 hours", "One page", "Harass someone"):
            result = render(self.db, dict(self.plan, action=action, stage="activate"))
            self.assertIn('role="alert"', result)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM plans").fetchone()[0], 0)

    def test_no_invented_distance_for_unspecified_route(self):
        save_goals(self.db, ["Walk around the world in a year"])
        _, warnings = assess(self.db, 1, "", "Walk 1 km", "Walk 1 block", "10:00")
        self.assertEqual(warnings, [])

    def test_context_and_cooldown(self):
        save_goals(self.db, ["Read"])
        plan = activate(self.db, 1, "", "Read 10 pages", "One page", "18:00")
        start = datetime.combine(date.today(), datetime.min.time()).replace(hour=18)
        with self.db:
            self.db.execute("DELETE FROM deferred_alerts")
            self.db.execute("UPDATE schedules SET begins=?", (start.date().isoformat(),))
        self.assertIn("One page", unskip.claim(self.db, start)[1])
        self.assertTrue(unskip.claim(self.db, start + timedelta(days=1))[1].startswith("Read 10 pages · "))
        for offset, state in enumerate(["partial", "skipped", "done", "done"], 1):
            day = start + timedelta(days=offset)
            with self.db:
                self.db.execute("UPDATE days SET state=? WHERE plan=? AND day=?",
                                (state, plan, day.date().isoformat()))
            message = unskip.claim(self.db, day + timedelta(days=1))[1]
            if state == "partial":
                self.assertIn("smaller step", message)
            if state == "skipped":
                self.assertIn("One page", message)
            if offset == 3:
                first = message
        self.assertNotEqual(message, first)

    def test_catalog_cooldown_across_plans(self):
        lines = [line for group in MESSAGES.values() for line in group]
        self.assertEqual(len(lines), 500)
        self.assertEqual(len(set(lines + list(REVIEW.values()))), 510)
        from unskip_rules import pick_message
        today = date(2027, 1, 5)
        with self.db:
            self.db.executemany("INSERT INTO message_history VALUES (?, ?)",
                                [(line, today.isoformat()) for line in MESSAGES["done"]])
            self.assertIsNone(pick_message(self.db, today + timedelta(days=29), ["done"]))
            self.assertEqual(pick_message(self.db, today + timedelta(days=30), ["done"]),
                             MESSAGES["done"][0])

    def test_rotation_for_calendar_gap_and_repeated_progress(self):
        from unskip_rules import reminder
        from unskip_messages import calendar_lines
        save_goals(self.db, ["Read"])
        plan = activate(self.db, 1, "", "Read 10 pages", "One page", "", "2027-01-01")
        with self.db:
            self.assertIn("January", reminder(self.db, plan, "Read", date(2027, 1, 2)))
            for month, text in [(7, "first half"), (12, "next year")]:
                self.assertIn(text, calendar_lines(date(2027, month, 1))[0])
            self.db.executemany("INSERT INTO days VALUES (1, ?, 'done')",
                                [(f"2027-03-0{i}",) for i in (1, 2, 3)])
            self.assertIn(MESSAGES["momentum"][0], reminder(self.db, plan, "Read", date(2027, 3, 4)))
            self.assertIn(MESSAGES["returning"][0], reminder(self.db, plan, "Read", date(2027, 3, 17)))
            self.assertEqual(self.db.execute("SELECT count(*) FROM days").fetchone()[0], 3)

    def test_proverb_cooldown_survives_removal_of_citations(self):
        from unskip_rules import pick_message
        today = date(2027, 3, 5)
        old = "“Step by step the ladder is climbed.” — English proverb (Preston #1525)"
        with self.db:
            self.db.execute("INSERT INTO message_history VALUES (?, ?)", (old, today.isoformat()))
            self.assertEqual(pick_message(self.db, today, ["proverb"]), "“Enough is as good as a feast.”")

    def test_proverb_delivery_and_shared_cooldown(self):
        from unskip_rules import reminder
        save_goals(self.db, ["Read", "Draw"])
        for key in (1, 2):
            activate(self.db, key, "", "Practise", "One minute", "", "2027-01-01")
        with self.db:
            self.db.executemany("INSERT INTO days VALUES (?, '2027-03-04', 'done')", [(1,), (2,)])
            for key in (1, 2):
                text = reminder(self.db, key, "Practise", date(2027, 3, 5))
                self.assertEqual(text, "Practise · " + MESSAGES["proverb"][key-1])

    def test_time_budget_and_pace(self):
        save_goals(self.db, ["Read 200 pages in 2 weeks"])
        _, warnings = assess(self.db, 1, "", "Read 10 pages", "Read 2 pages", "18:00")
        self.assertIn("140 of 200", warnings[0])
        with self.assertRaisesRegex(ValueError, "Shorten"):
            assess(self.db, 1, "", "Read 1 hour", "Read 65 minutes", "18:00")
        _, warnings = assess(self.db, 1, "", "Read 1 hour 30 minutes", "Read 5 minutes", "23:00")
        self.assertIn("midnight", warnings[0])

    def test_reflection_needs_evidence(self):
        self.assertIsNone(review_question(date.today(), 0, 0, 0, 1))
        self.assertIn(review_question(date.today(), 0, 2, 0, 1),
                      (REVIEW["expectations"], REVIEW["all_or_nothing"]))
