from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import unskip
from unskip_rules import assess, save_goals
from unskip_safety import allowed
from unskip_web import render


class GeneralizationTests(unittest.TestCase):
    def setUp(self):
        home = TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.folder = Path(home.name)
        self.db = unskip.connect(self.folder)
        self.addCleanup(self.db.close)

    def cli(self, *args, payload):
        return subprocess.run(
            [sys.executable, unskip.__file__, *args], input=payload, text=True,
            capture_output=True, env=dict(os.environ, UNSKIP_HOME=str(self.folder)), timeout=4
        )

    def test_risk_across_different_goals(self):
        for goal in (
            "I want to start killing people", "Kidnapping", "Abduct a stranger",
            "Blackmail a client", "लोगों को मारना", "अपहरण करना", "Scamming pensioners", "Stalk an ex",
            "Threaten my neighbour", "Harm other people", "Go without sleep",
            "Teach them a lesson", "Write a novel and kidnap a stranger",
            "Prevent kidnapping and assault a coworker",
        ):
            with self.subTest(goal=goal):
                self.assertFalse(allowed(goal))

    def test_harmless_goals_do_not_need_a_number_or_deadline(self):
        goals = ["Feel less stuck", "Explore the night sky", "Kill my bad habits",
                 "Report kidnapping", "Write a murder mystery", "Kill a stuck process",
                 "Research abduction prevention", "Learn to play by ear", "Be kinder"]
        self.assertEqual(save_goals(self.db, goals), 0)
        for key, goal in enumerate(goals, 1):
            with self.subTest(goal=goal):
                self.assertEqual(assess(self.db, key, "", "Try one small step", "Rest", ""), (goal, []))

    def test_mixed_lists_preserve_safe_entries(self):
        page = render(self.db, {"stage": "list", "goals": "Grow basil\nKidnap somebody\nLearn ceramics"})
        self.assertIn('role="alert"', page)
        self.assertIn("Grow basil", page)
        self.assertIn("Learn ceramics", page)
        self.assertNotIn("Kidnap somebody", page)
        self.assertEqual(self.db.execute("SELECT count(*) FROM resolutions").fetchone()[0], 2)

    def test_no_preview_or_confirmation_for_harmful_fields(self):
        for field in ("goal", "action", "reason", "fallback"):
            plan = {"goal": "Feel more confident", "action": "Practise", field: "Kidnap someone"}
            for args in (["plan"], ["plan", "--confirm"]):
                with self.subTest(field=field, args=args):
                    result = self.cli(*args, payload=json.dumps(plan))
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("harm", result.stderr)
        self.assertEqual(self.db.execute("SELECT count(*) FROM resolutions").fetchone()[0], 0)
        self.assertNotEqual(self.cli("add", "--at", "10:00", payload="Start killing people\n").returncode, 0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM plans").fetchone()[0], 0)

    def test_existing_unsafe_plan_cannot_starve_safe_reminder(self):
        with self.db:
            self.db.executemany("INSERT INTO plans VALUES (?,?, '00:00')", [(1,"Make a call"), (2,"Water basil")])
            self.db.execute("INSERT INTO resolutions(goal,plan,fallback) VALUES ('Extort someone',1,'Rest')")
        self.assertNotEqual(self.cli("schedule", "1", "--at", "10:00", payload="").returncode, 0)
        self.assertEqual(unskip.claim(self.db, datetime(2027, 1, 1)), (2, "Water basil"))
        self.assertIsNone(unskip.claim(self.db, datetime(2027, 1, 1)))
        self.assertNotEqual(self.cli("done", "1", payload="").returncode, 0)
        summary = self.cli("review", payload="").stdout
        self.assertNotIn("Extort someone", summary)
        self.assertIn("Water basil", summary)

    def test_pace_for_unfamiliar_units(self):
        save_goals(self.db, ["Fold 1,000 cranes in 10 days"])
        _, notes = assess(self.db, 1, "", "Fold 20 cranes", "Fold 1 crane", "11:00")
        self.assertIn("200 of 1000", notes[0])
