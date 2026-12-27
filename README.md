# Unskip

Unskip shows a daily commitment in a separate terminal when a coding turn ends. It can also run on the clock. This early macOS prototype uses Python 3.11+ and the standard library.

## Try it locally

From the repository root, add a fictional reminder and start the viewer. Enter the reminder text when prompted.

```sh
python unskip.py add --at 00:00
python unskip.py watch
```

In a second terminal in the same directory, simulate a turn ending. Check the viewer, then record completion using the ID printed when you added the plan.

```sh
/bin/sh turn-ended.sh </dev/null
python unskip.py status
python unskip.py done 1
```

Use `python unskip.py watch --scheduled` for clock-based delivery instead. Press Ctrl+C to stop. The viewer must be running. The default viewer ignores signals sent before it started. Neither mode installs a background service.

The first eligible turn after the chosen local time claims one reminder. Each plan can be shown once per local calendar day. The database records the claim before printing, so an interrupted viewer can lose a reminder. A shown reminder counts as complete only after you log it.

## Privacy and scope

Data lives in `~/.unskip` as local, unencrypted SQLite. To isolate a trial, set `UNSKIP_HOME` to the same private temporary directory in both terminals. The shell adapter discards stdin and updates an empty timestamp file. Only the viewer and CLI read the plans. No model or network connection is required.

The adapter has been tested with simulated events. Live Claude Code and Codex integration, automatic installation, a browser editor and adaptive reviews are planned. The [product plan](docs/resolution-reminders.md) describes the intended experience.

## Verify

```sh
python -m unittest discover -s tests -v
```
