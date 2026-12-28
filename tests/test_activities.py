from contextlib import closing, redirect_stdout
from datetime import date
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import unskip
import unskip_activities as activities
from unskip_web import render


class ActivityTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.plan = dict(goal="Move", action="Practise for ten minutes", begins="2020-01-01",
                         activities="Gym=52, Yoga=52")

    def cli(self, *args, data=None, fail=False):
        result = subprocess.run([sys.executable, unskip.__file__, *args], input=json.dumps(data),
                                env=dict(os.environ, UNSKIP_HOME=str(self.home)), text=True,
                                capture_output=True, timeout=5)
        self.assertEqual(result.returncode, 2 if fail else 0, result.stderr)
        return result.stderr if fail else result.stdout

    def test_same_day_duplicate_and_independent_corrections(self):
        self.assertEqual(json.loads(self.cli("plan", data=self.plan))["activities"], {"Gym":52, "Yoga":52})
        self.assertIn("0 commitments", self.cli("status"))
        self.cli("plan", "--confirm", data=self.plan)
        self.cli("done", "1", "gym")
        self.cli("done", "1", "Gym", "YOGA", "Yoga")
        review = self.cli("review", "1")
        self.assertIn("Gym 1/52 · Yoga 1/52", review)
        self.assertIn("2/104 toward annual targets", review)
        self.assertIn("2 completed", review)
        self.assertIn("Yoga 52/year (done)", self.cli("status"))
        self.cli("partial", "1", "Yoga")
        self.assertIn("1 completed, 1 partial", self.cli("review"))
        self.cli("skip", "1", "Yoga")
        self.assertIn("1 completed, 0 partial, 1 skipped", self.cli("review"))
        self.cli("undo", "1", "Yoga")
        self.assertIn("Gym 1/52 · Yoga 0/52", self.cli("review"))
        self.cli("undo", "1", "Gym")
        self.assertIn("0/104", self.cli("review"))

    def test_no_implicit_credit_or_partial_writes(self):
        self.cli("plan", "--confirm", data=self.plan)
        self.cli("done", "1", fail=True)
        self.cli("done", "1", "Gym", "Swim", fail=True)
        self.cli("schedule", "1", "--quiet", "--annual", "90", fail=True)
        self.cli("activities", "1", "Sport=52,Yoga=52", fail=True)
        self.assertIn("0/104", self.cli("review"))
        self.cli("schedule", "1", "--quiet", "--from", "2999-01-01")
        self.cli("done", "1", "Gym", fail=True)
        self.assertIn("upcoming", self.cli("status"))
        self.assertNotIn("sessions", self.cli("review"))

    def test_existing_plan_keeps_ambiguous_history(self):
        self.cli("plan", "--confirm", data=dict(self.plan, activities="", annual="104"))
        self.cli("done", "1")
        self.cli("activities", "1", "Gym=52,Yoga=12", fail=True)
        self.cli("activities", "1", "Gym=52,Yoga=52")
        self.cli("done", "1", "Gym", fail=True)
        review = self.cli("review")
        self.assertIn("activity unknown): 1", review)
        self.assertIn("0/104", review)

    def test_separate_targets_and_calendar_rollover(self):
        self.cli("plan", "--confirm", data=dict(self.plan, activities="Piano=1, Bass guitar=2"))
        with closing(unskip.connect(self.home)) as db, db:
            for day in ("2026-12-30", "2026-12-31"):
                activities.record(db, 1, day, ["Piano"], "done")
            out = StringIO()
            with redirect_stdout(out):
                unskip.review(db, date(2026, 12, 31))
            self.assertIn("2 sessions · 1/3", out.getvalue())
            activities.record(db, 1, "2027-01-01", ["Bass guitar"], "done")
            out = StringIO()
            with redirect_stdout(out):
                unskip.review(db, date(2027, 1, 1))
            self.assertIn("Piano 0/1 · Bass guitar 1/2", out.getvalue())

    def test_web_and_validation(self):
        for invalid in ["Gym=1,gym=2", "Gym=0", "Run=367", "Kidnap people=1", "Gym"]:
            with self.assertRaises(ValueError):
                activities.parse(invalid)
        with closing(unskip.connect(self.home)) as db:
            render(db, dict(stage="list", goals="Music"))
            form = dict(action="Practise music", key="1", activities="Piano=52, Cello=52")
            self.assertIn("Piano 52/year", render(db, dict(form, stage="review")))
            self.assertIn("done 1 Piano", render(db, dict(form, stage="activate")))
            self.assertEqual(activities.read(db, 1), {"Piano":52, "Cello":52})
