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
import tomllib

from unskip_display import MODES, SPINNERS, TIPS


ROOT = Path(__file__).resolve().parent
MARKER = ".unskip-install.json"


def runtime_files():
    """Install the same modules that ship in the standalone wheel."""
    with (ROOT / "pyproject.toml").open("rb") as stream:
        modules = tomllib.load(stream)["tool"]["setuptools"]["py-modules"]
    if "unskip" not in modules or not all(name.isidentifier() for name in modules):
        raise ValueError("Invalid runtime module list in pyproject.toml")
    return [f"{name}.py" for name in modules]


def paths(client):
    if client == "antigravity":
        base = Path.home() / ".gemini"
        return base / "config/skills/unskip", base / "antigravity-cli/settings.json"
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
    if record.get("hook") and record["hook"] in groups:
        groups.remove(record["hook"])
        if not groups and record["added_stop"]:
            del hooks["Stop"]
        if not hooks and record["added_hooks"]:
            del settings["hooks"]
    # Older releases recorded the installed spinner alone.
    if record.get("spinner") and settings.get("spinnerVerbs") == record["spinner"]:
        del settings["spinnerVerbs"]

    for key, change in record.get("display", {}).items():
        if settings.get(key) == change["installed"]:
            if "original" in change:
                settings[key] = change["original"]
            else:
                del settings[key]
        elif key in settings and key == "statusLine" and isinstance(settings[key], dict):
            if settings[key].get("command") == change["installed"]["command"]:
                raise ValueError("Custom status line edits detected. Remove the Unskip command before updating.")


def configure_display(client, settings, record, command):
    mode = record["mode"]

    def set_value(key, value):
        change = {"installed": value}
        if key in settings:
            change["original"] = settings[key]
        record["display"][key] = change
        settings[key] = value

    if client == "antigravity":
        if "statusLine" in settings:
            raise ValueError("Antigravity already has a custom status line. Save it and clear it before installing.")
        set_value("statusLine", {"type": "command", "command": f"{command} statusline --mode {mode}",
                                 "stack_with_default": True})
    elif client == "claude" and mode != "reminders-only":
        replace = mode == "immersive"
        if replace or "spinnerVerbs" not in settings:
            set_value("spinnerVerbs", {"mode": "replace" if replace else "append", "verbs": SPINNERS})
        if replace or "spinnerTipsOverride" not in settings:
            set_value("spinnerTipsOverride", {"label": "Unskip", "excludeDefault": replace, "tips": TIPS})
        if replace:
            set_value("spinnerTipsEnabled", True)


def configure(client, remove=False, mode=None):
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
        return False
    original, settings = read_settings(path)
    if marker.exists():
        previous = json.loads(marker.read_text())
        if previous["settings"] != str(path):
            raise ValueError("Restore the original configuration directory before updating.")
        if inventory(target) != previous["files"]:
            raise ValueError(f"Installed files have changed. Preserve your edits before replacing {target}.")
        remove_entries(settings, previous)
        mode = mode or previous.get("mode")

    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp, ExitStack() as rollback:
        staging = Path(tmp) / "new"
        if not remove:
            command = shlex.join([sys.executable, str(target / "scripts/unskip.py")])
            mode = mode or ("reminders-only" if client == "codex" else "subtle")
            record = dict(settings=str(path), mode=mode, display={})
            configure_display(client, settings, record, command)
            if client != "antigravity":
                handler = command + " hook"
                if client == "codex" and mode != "reminders-only":
                    handler += f" --mode {mode}"
                hook = {"hooks": [{"type": "command", "command": handler, "timeout": 3}]}
                record.update(hook=hook, added_hooks="hooks" not in settings)
                hooks = settings.setdefault("hooks", {})
                if not isinstance(hooks, dict) or not isinstance(hooks.get("Stop", []), list):
                    raise ValueError(f"Unexpected hook format in {path}")
                record["added_stop"] = "Stop" not in hooks
                hooks.setdefault("Stop", []).append(hook)

            scripts = staging / "scripts"
            staging.mkdir(mode=0o700)
            scripts.mkdir()
            for source in runtime_files():
                shutil.copyfile(ROOT / source, scripts / source)
            skill = ROOT / "skills/unskip"
            instructions = (skill / "SKILL.md").read_text()
            if client == "claude":
                instructions = instructions.replace("---\n", "---\ndisable-model-invocation: true\n", 1)
            elif client == "codex":
                shutil.copytree(skill / "agents", staging / "agents")
            else:
                instructions = instructions.replace(
                    "A reminder appears at the first eligible agent turn after the chosen time.",
                    "Antigravity CLI shows reminders on eligible idle status line updates.")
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
        name = "$unskip" if client == "codex" else "/unskip"
        review = "review /hooks and " if client != "antigravity" else ""
        print(f"{client} ({mode}): restart, {review}invoke {name}.")
        if client == "claude" and mode == "subtle":
            for key in ("spinnerVerbs", "spinnerTipsOverride"):
                if key not in record["display"]:
                    print(f"Kept your existing {key}.")
    return True


def main():
    executables = {"claude": "claude", "codex": "codex", "antigravity": "agy"}
    bundles = {"both": ("claude", "codex"), "all": tuple(executables)}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client", choices=[*executables, *bundles])
    parser.add_argument("--force", action="store_true", help="Also configure clients missing from PATH")
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--mode", choices=MODES, help="Set display mode, preserving it on future upgrades")
    options.add_argument("--uninstall", action="store_true")
    args = parser.parse_args()
    if args.force and args.uninstall:
        parser.error("--force only applies to installation")
    succeeded = skipped = failed = 0
    for client in bundles.get(args.client, (args.client,)):
        try:
            binary = executables[client]
            if not args.uninstall and not args.force and not shutil.which(binary):
                print(f"{client}: skipped ({binary} missing from PATH).")
                skipped += 1
                continue
            if configure(client, args.uninstall, args.mode):
                succeeded += 1
            else:
                skipped += 1
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            print(f"{client}: failed ({error})", file=sys.stderr)
            failed += 1
    action = "removed" if args.uninstall else "installed"
    print(f"{succeeded} {action}, {skipped} skipped, {failed} failed.")
    if not args.uninstall and not succeeded and not failed:
        print("Use python unskip.py init or python unskip.py web for standalone setup.")
        print("To preconfigure missing clients, repeat the install command with --force.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
