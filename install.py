"""Install or remove a self-contained Unskip skill from a local checkout."""
import argparse
import hashlib
from contextlib import ExitStack
import json
import os
from pathlib import Path
import shlex
import shutil
import sys
import tempfile


ROOT = Path(__file__).resolve().parent
SPINNERS = [
    "Negotiating with tomorrow",
    "Debugging the snooze button",
    "Compiling good intentions",
    "Looking for January you",
    "Refactoring excuses",
    "Checking the human backlog",
]
RUNTIME = ("unskip.py", "unskip_rules.py", "unskip_messages.py", "unskip_web.py", "unskip_schedule.py", "unskip_safety.py")
MARKER = ".unskip-install.json"


def paths(client):
    if client == "claude":
        base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
        return base / "skills/unskip", base / "settings.json"
    base = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    return Path.home() / ".agents/skills/unskip", base / "hooks.json"


def inventory(folder):
    files = {}
    for item in folder.rglob("*"):
        if item.is_symlink():
            raise ValueError(f"Unexpected symlink in installed skill: {item}")
        if item.is_dir() or item == folder / MARKER:
            continue
        if item.parent.name == "__pycache__" and item.suffix == ".pyc":
            continue
        files[str(item.relative_to(folder))] = hashlib.sha256(item.read_bytes()).hexdigest()
    return files


def read_settings(path):
    if path.is_symlink():
        raise ValueError(f"Cannot safely replace a settings symlink: {path}")
    original = path.read_bytes() if path.exists() else None
    settings = json.loads(original) if original is not None else {}
    if not isinstance(settings, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return original, settings


def write_settings(path, original, settings):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        stream.write((json.dumps(settings, ensure_ascii=False, indent=2) + "\n").encode())
    try:
        if (path.read_bytes() if path.exists() else None) != original:
            raise ValueError(f"{path} changed during setup. Retry the command.")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def remove_entries(settings, record):
    hooks = settings.get("hooks", {})
    groups = hooks.get("Stop", [])
    if record["hook"] in groups:
        groups.remove(record["hook"])
        if not groups and record["added_stop"]:
            del hooks["Stop"]
        if not hooks and record["added_hooks"]:
            del settings["hooks"]
    if record["spinner"] and settings.get("spinnerVerbs") == record["spinner"]:
        del settings["spinnerVerbs"]


def configure(client, remove=False):
    target, path = paths(client)
    if not target.is_absolute() or not path.is_absolute():
        raise ValueError("Use absolute configuration directories.")
    if target.is_symlink():
        raise ValueError(f"Existing skill is a symlink. Review {target} first.")
    marker = target / MARKER
    if target.exists() and not marker.is_file():
        raise ValueError(f"Existing skill is unmanaged. Review {target} first.")
    if remove and not target.exists():
        print(f"{client}: already removed.")
        return
    original, settings = read_settings(path)
    if marker.exists():
        previous = json.loads(marker.read_text())
        if previous["settings"] != str(path):
            raise ValueError("Restore the original configuration directory before updating.")
        if inventory(target) != previous["files"]:
            raise ValueError(f"Installed files have changed. Preserve your edits before replacing {target}.")
        remove_entries(settings, previous)

    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp, ExitStack() as rollback:
        staging = Path(tmp) / "new"
        if not remove:
            command = shlex.join([sys.executable, str(target / "scripts/unskip.py")])
            hook = {"hooks": [{"type": "command", "command": command + " hook", "timeout": 3}]}
            record = dict(settings=str(path), hook=hook, spinner=None,
                          added_hooks="hooks" not in settings)
            hooks = settings.setdefault("hooks", {})
            if not isinstance(hooks, dict) or not isinstance(hooks.get("Stop", []), list):
                raise ValueError(f"Unexpected hook format in {path}")
            record["added_stop"] = "Stop" not in hooks
            hooks.setdefault("Stop", []).append(hook)
            if client == "claude" and "spinnerVerbs" not in settings:
                record["spinner"] = {"mode": "append", "verbs": SPINNERS}
                settings["spinnerVerbs"] = record["spinner"]

            scripts = staging / "scripts"
            scripts.mkdir(parents=True)
            for source in RUNTIME:
                shutil.copyfile(ROOT / source, scripts / source)
            skill = ROOT / "skills/unskip"
            instructions = (skill / "SKILL.md").read_text()
            if client == "claude":
                instructions = instructions.replace("---\n", "---\ndisable-model-invocation: true\n", 1)
            else:
                shutil.copytree(skill / "agents", staging / "agents")
            instructions += f"\nFor this installation replace the unskip executable in examples with `{command}`.\n"
            (staging / "SKILL.md").write_text(instructions)
            record["files"] = inventory(staging)
            (staging / MARKER).write_text(json.dumps(record))

        if target.exists():
            old = target.rename(Path(tmp) / "old")
            rollback.callback(old.rename, target)
        if not remove:
            staging.rename(target)
            rollback.callback(target.rename, staging)
        if settings != (json.loads(original) if original is not None else {}):
            write_settings(path, original, settings)
        rollback.pop_all()

    if remove:
        print(f"{client}: removed. Your local plans are retained.")
    else:
        name = "/unskip" if client == "claude" else "$unskip"
        print(f"{client}: restart, review the Stop command in /hooks and invoke {name}.")
        if client == "claude" and not record["spinner"]:
            print("Kept your custom spinner verbs. Unskip spinner phrases were skipped.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client", choices=["claude", "codex", "both"])
    parser.add_argument("--uninstall", action="store_true")
    args = parser.parse_args()
    clients = ("claude", "codex") if args.client == "both" else (args.client,)
    for client in clients:
        try:
            configure(client, args.uninstall)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            parser.error(f"{client}: {error}")
