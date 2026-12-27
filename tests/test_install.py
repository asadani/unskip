import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]


class InstallationTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory(prefix="unskip test ")
        self.addCleanup(folder.cleanup)
        home = Path(folder.name)
        self.env = dict(os.environ, HOME=str(home), CODEX_HOME=str(home / ".codex"),
                        CLAUDE_CONFIG_DIR=str(home / ".claude"), UNSKIP_HOME=str(home / "data"))
        self.claude = home / ".claude/settings.json"
        self.codex = home / ".codex/hooks.json"
        self.skill = home / ".agents/skills/unskip"
        self.event = {"hook_event_name": "Stop", "last_assistant_message": "fictional private task"}
        self.plan = {"goal": "Read books", "action": "Read 10 pages", "reason": "Private reason",
                     "fallback": "One page", "start": "00:00"}

    def run_command(self, *args, data=None, check=True):
        return subprocess.run(args, env=self.env, cwd=self.skill.parents[2], text=True,
                              input=json.dumps(data), capture_output=True, check=check, timeout=5)

    def install(self, *args, check=True):
        return self.run_command(sys.executable, ROOT / "install.py", *args, check=check)

    def hook(self, config):
        command = json.loads(config.read_text())["hooks"]["Stop"][-1]["hooks"][0]["command"]
        return shlex.split(command)

    def test_round_trip_and_repeat(self):
        original = {"theme": "light", "hooks": {"Stop": [{"hooks": []}]}}
        self.claude.parent.mkdir()
        self.claude.write_text(json.dumps(original))
        self.install("both")
        self.install("both")
        config = json.loads(self.claude.read_text())
        self.assertEqual(len(config["hooks"]["Stop"]), 2)
        self.assertIn("Compiling good intentions", config["spinnerVerbs"]["verbs"])
        self.assertIn("disable-model-invocation: true",
                      (self.claude.parent / "skills/unskip/SKILL.md").read_text())
        self.assertIn("allow_implicit_invocation: false",
                      (self.skill / "agents/openai.yaml").read_text())
        claude, codex = self.hook(self.claude), self.hook(self.codex)
        cli = claude[:-1]
        self.assertIn("Read 10 pages", self.run_command(*cli, "plan", data=self.plan).stdout)
        self.assertIn("0 commitments", self.run_command(*cli, "status").stdout)
        self.run_command(*cli, "plan", "--confirm", data=self.plan)
        self.assertIn("Already active", self.run_command(*cli, "plan", "--confirm", data=self.plan).stdout)
        self.assertEqual(self.run_command(*claude, data=self.event).stdout, "")
        # Advance past the first eligible day without waiting for midnight.
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(Path(self.env["UNSKIP_HOME"]) / "plans.sqlite")) as db, db:
            db.execute("UPDATE schedules SET begins='2020-01-01'")
        self.assertEqual(self.run_command(*claude, data=dict(self.event, agent_id="child")).stdout, "")
        result = self.run_command(*claude, data=self.event)
        self.assertEqual(json.loads(result.stdout), {"systemMessage": "Unskip [1] Read 10 pages · Smaller option: One page"})
        self.assertEqual(result.stderr, "")
        self.assertEqual(self.run_command(*codex, data=self.event).stdout, "")
        config["theme"] = "dark"
        self.claude.write_text(json.dumps(config))
        self.install("both", "--uninstall")
        self.install("both", "--uninstall")
        self.assertEqual(json.loads(self.claude.read_text()), dict(original, theme="dark"))
        self.assertEqual(json.loads(self.codex.read_text()), {})
        self.assertFalse(self.skill.exists())
        self.assertIn("Read 10 pages", self.run_command(sys.executable, ROOT / "unskip.py", "status").stdout)

    def test_clean_home_only_uses_local_storage(self):
        self.env.pop("UNSKIP_HOME")
        home = Path(self.env["HOME"])
        self.install("both")
        cli = self.hook(self.claude)[:-1]
        self.run_command(*cli, "plan", "--confirm", data=self.plan)
        self.run_command(*cli, "done", "1")
        other_cli = self.hook(self.codex)[:-1]
        self.assertIn("1 completed", self.run_command(*other_cli, "review", "1").stdout)
        self.assertEqual({entry.name for entry in home.iterdir()},
                         {".unskip", ".codex", ".agents", ".claude"})
        self.assertEqual(list((home / ".unskip").iterdir()), [home / ".unskip/plans.sqlite"])

    def test_custom_spinner_and_malformed_file(self):
        self.claude.parent.mkdir()
        original = {"spinnerVerbs": {"mode": "replace", "verbs": ["Custom"]}}
        self.claude.write_text(json.dumps(original))
        self.install("claude")
        self.assertEqual(json.loads(self.claude.read_text())["spinnerVerbs"], original["spinnerVerbs"])
        self.install("claude", "--uninstall")
        self.assertEqual(json.loads(self.claude.read_text()), original)
        self.claude.write_text("{invalid")
        self.assertNotEqual(self.install("claude", check=False).returncode, 0)
        self.assertEqual(self.claude.read_text(), "{invalid")

    def test_preserves_user_edits_inside_managed_skill(self):
        self.install("codex")
        extra = self.skill / "notes.md"
        extra.write_text("Keep this")
        self.assertNotEqual(self.install("codex", "--uninstall", check=False).returncode, 0)
        self.assertEqual(extra.read_text(), "Keep this")

    def test_unmanaged_skill_is_preserved(self):
        self.skill.mkdir(parents=True)
        existing = self.skill / "SKILL.md"
        existing.write_text("user content")
        self.assertNotEqual(self.install("codex", check=False).returncode, 0)
        self.assertEqual(existing.read_text(), "user content")
        self.assertFalse(self.codex.exists())
