import json
from datetime import datetime, timedelta
import sqlite3
from contextlib import closing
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
        binaries = TemporaryDirectory()
        self.addCleanup(binaries.cleanup)
        self.bin = Path(binaries.name)
        for name in ("claude", "codex", "agy"):
            (self.bin / name).symlink_to(sys.executable)
        self.env = dict(os.environ, HOME=str(home), PATH=str(self.bin), CODEX_HOME=str(home / ".codex"),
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

    def test_no_agents_and_explicit_preconfiguration(self):
        self.env["PATH"] = str(self.bin / "empty")
        result = self.install("all", "--mode", "immersive")
        self.assertIn("0 installed, 3 skipped, 0 failed", result.stdout)
        self.assertIn("python unskip.py init", result.stdout)
        self.assertEqual(list(Path(self.env["HOME"]).iterdir()), [])
        self.install("codex", "--force", "--mode", "immersive")
        self.assertTrue(self.skill.is_dir())
        self.assertIn("immersive", self.hook(self.codex))
        self.assertIn("1 removed, 2 skipped", self.install("all", "--uninstall").stdout)
        self.assertFalse(self.skill.exists())
        self.assertIn("0 removed, 3 skipped", self.install("all", "--uninstall").stdout)

    def test_only_antigravity_available(self):
        for name in ("claude", "codex"):
            (self.bin / name).unlink()
        for _ in range(2):
            result = self.install("all", "--mode", "immersive")
            self.assertIn("1 installed, 2 skipped, 0 failed", result.stdout)
            self.assertEqual(os.listdir(self.env["HOME"]), [".gemini"])
            self.assertTrue((Path(self.env["HOME"]) / ".gemini/config/skills/unskip/SKILL.md").is_file())

    def test_bundle_continues_after_invalid_settings(self):
        self.codex.parent.mkdir()
        self.codex.write_text("{broken")
        result = self.install("all", "--force", check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("codex: failed", result.stderr)
        self.assertIn("2 installed, 0 skipped, 1 failed", result.stdout)
        self.assertEqual(self.codex.read_text(), "{broken")
        self.assertFalse(self.skill.exists())
        self.assertTrue(self.claude.is_file())
        self.assertTrue((Path(self.env["HOME"]) / ".gemini/antigravity-cli/settings.json").is_file())

    def test_blocked_config_directory_does_not_stop_bundle(self):
        self.claude.parent.write_text("keep")
        result = self.install("both", check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("claude: failed", result.stderr)
        self.assertEqual(self.claude.parent.read_text(), "keep")
        self.assertTrue(self.skill.is_dir())

    def test_client_specific_skill_metadata(self):
        self.install("all")
        claude = self.claude.parent / "skills/unskip"
        antigravity = Path(self.env["HOME"]) / ".gemini/config/skills/unskip"
        for folder in (claude, self.skill, antigravity):
            with self.subTest(folder=folder):
                metadata = folder / "agents/openai.yaml"
                self.assertEqual(metadata.exists(), folder == self.skill)
                header, body = (folder / "SKILL.md").read_text().split("\n---\n", 1)
                self.assertEqual("disable-model-invocation: true" in header, folder == claude)
                self.assertNotIn("disable-slash-command: true", header)
                self.assertIn("/unskip", header)
                self.assertEqual("idle status line" in body, folder == antigravity)
        self.assertEqual((self.skill / "agents/openai.yaml").read_bytes(),
                         (ROOT / "skills/unskip/agents/openai.yaml").read_bytes())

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
        self.assertEqual(self.run_command(*cli, "quote").stdout.strip(), "“Step by step the ladder is climbed.”")
        self.assertIn("Read 10 pages", self.run_command(*cli, "plan", data=self.plan).stdout)
        self.assertIn("0 commitments", self.run_command(*cli, "status").stdout)
        self.run_command(*cli, "plan", "--confirm", data=self.plan)
        self.assertIn("Already saved", self.run_command(*cli, "plan", "--confirm", data=self.plan).stdout)
        self.assertEqual(self.run_command(*claude, data=self.event).stdout, "")
        # Advance past the first eligible day without waiting for midnight.
        with closing(sqlite3.connect(Path(self.env["UNSKIP_HOME"]) / "plans.sqlite")) as db, db:
            db.execute("DELETE FROM deferred_alerts")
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

    def test_switch_modes_and_restore_existing_display(self):
        original = {"spinnerVerbs": {"mode": "append", "verbs": ["My own"]},
                    "spinnerTipsOverride": {"tips": ["Personal"]}, "spinnerTipsEnabled": False}
        self.claude.parent.mkdir()
        self.claude.write_text(json.dumps(original))
        self.install("claude", "--mode", "immersive")
        self.install("claude")
        settings = json.loads(self.claude.read_text())
        self.assertTrue(settings["spinnerTipsEnabled"])
        self.assertEqual(settings["spinnerVerbs"]["mode"], "replace")
        self.assertEqual(len(set(settings["spinnerVerbs"]["verbs"])), 36)
        self.assertEqual(len(set(settings["spinnerTipsOverride"]["tips"])), 24)
        self.assertTrue(settings["spinnerTipsOverride"]["excludeDefault"])
        self.install("claude", "--mode", "reminders-only")
        settings = json.loads(self.claude.read_text())
        self.assertEqual(len(settings.pop("hooks")["Stop"]), 1)
        self.assertEqual(settings, original)
        self.install("claude", "--uninstall")
        self.assertEqual(json.loads(self.claude.read_text()), original)

    def test_legacy_spinner_upgrade(self):
        self.install("claude")
        settings = json.loads(self.claude.read_text())
        marker = self.claude.parent / "skills/unskip/.unskip-install.json"
        record = json.loads(marker.read_text())
        record.pop("display")
        record.pop("mode")
        settings.pop("spinnerTipsOverride")
        record["spinner"] = settings["spinnerVerbs"] = {"mode":"append", "verbs":["Old"]}
        marker.write_text(json.dumps(record))
        self.claude.write_text(json.dumps(settings))
        self.install("claude", "--mode", "immersive")
        self.install("claude", "--mode", "subtle")
        config = json.loads(self.claude.read_text())
        self.assertFalse(config["spinnerTipsOverride"]["excludeDefault"])
        self.assertEqual(config["spinnerVerbs"]["mode"], "append")
        self.install("claude", "--uninstall")
        self.assertEqual(json.loads(self.claude.read_text()), {})

    def test_codex_frequency_and_day_rollover(self):
        from unskip_display import turn_tip
        start = datetime(2027, 1, 1, 8)
        with closing(sqlite3.connect(":memory:")) as db:
            self.assertIsNone(turn_tip(db, start, "reminders-only"))
            first = turn_tip(db, start, "immersive")
            self.assertTrue(first)
            self.assertIsNone(turn_tip(db, start + timedelta(minutes=119), "immersive"))
            self.assertNotEqual(first, turn_tip(db, start + timedelta(hours=2), "immersive"))
            self.assertTrue(turn_tip(db, start + timedelta(hours=4), "immersive"))
            self.assertIsNone(turn_tip(db, start + timedelta(hours=6), "immersive"))
            self.assertTrue(turn_tip(db, start + timedelta(days=1), "subtle"))
            self.assertIsNone(turn_tip(db, start + timedelta(hours=28), "subtle"))

    def test_codex_optional_tips_and_silence(self):
        self.install("codex", "--mode", "subtle")
        hook = self.hook(self.codex)
        result = self.run_command(*hook, data=self.event)
        self.assertEqual(list(json.loads(result.stdout)), ["systemMessage"])
        self.assertNotIn("private task", result.stdout)
        self.assertEqual(self.run_command(*hook, data=self.event).stdout, "")
        self.install("codex", "--mode", "reminders-only")
        self.assertEqual(self.run_command(*self.hook(self.codex), data=self.event).stdout, "")

    def test_antigravity_status_and_shared_claim(self):
        self.install("all", "--mode", "immersive")
        home = Path(self.env["HOME"])
        settings = home / ".gemini/antigravity-cli/settings.json"
        self.assertTrue((home / ".gemini/config/skills/unskip/SKILL.md").is_file())
        line = json.loads(settings.read_text())["statusLine"]
        self.assertTrue(line["stack_with_default"])
        command = shlex.split(line["command"])
        busy = {"agent_state":"working", "conversation_id":"test"}
        self.assertIn("Unskip", self.run_command(*command, data=busy).stdout)
        self.run_command(*command[:-3], "add", "--at", "00:00", data="Check the oven")
        # Simulate upgrading an older database via the idle callback alone.
        with closing(sqlite3.connect(Path(self.env["UNSKIP_HOME"]) / "plans.sqlite")) as db, db:
            db.execute("DROP TABLE deferred_alerts")
        idle = dict(busy, agent_state="idle")
        notice = self.run_command(*command, data=idle).stdout
        self.assertIn("Check the oven", notice)
        self.assertEqual(self.run_command(*command, data=idle).stdout, notice)
        self.assertEqual(self.run_command(*command, data=dict(idle, conversation_id="other")).stdout, "")
        self.assertEqual(self.run_command(*self.hook(self.claude), data=self.event).stdout, "")
        self.run_command(*command[:-3], "done", "1")
        self.assertEqual(self.run_command(*command, data=idle).stdout, "")
        self.install("antigravity", "--mode", "reminders-only")
        quiet = shlex.split(json.loads(settings.read_text())["statusLine"]["command"])
        self.assertEqual(self.run_command(*quiet, data=busy).stdout, "")
        self.install("all", "--uninstall")
        self.assertEqual(json.loads(settings.read_text()), {})

    def test_antigravity_respects_an_existing_command(self):
        path = Path(self.env["HOME"]) / ".gemini/antigravity-cli/settings.json"
        path.parent.mkdir(parents=True)
        original = {"statusLine":{"command":"custom"}}
        path.write_text(json.dumps(original))
        self.assertNotEqual(self.install("antigravity", check=False).returncode, 0)
        self.assertEqual(json.loads(path.read_text()), original)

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
