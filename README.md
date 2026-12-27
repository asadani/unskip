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

## Set up a resolution

Run `python unskip.py web` to open the browser on a temporary loopback port. Use `--no-open` to print the address instead. Stop setup with Ctrl+C when finished. Keep the reminder viewer running separately for delivery.

Use `python unskip.py init` in the terminal to paste a list, choose one goal and review a daily action and a smaller fallback. Leave the list blank on a later run to choose from saved goals. Declining activation retains the goal. Both setup paths check overlapping times, identical fallback wording, daily durations over 24 hours and a limited set of explicit harmful phrases. These English rules can miss intent or misread context. Review the plan yourself before activating it.

The viewer adds a smaller option on the activation day. It selects from nine short messages using yesterday's logged outcome, including a fallback after a skip. Each message has a 30-day cooldown across all plans. A missing log or exhausted pool produces a plain reminder. Quick reminders created with `add` stay plain.

Use the plan ID from `status` to update a day. The most recent entry replaces the previous outcome. Undo clears the recorded outcome and suppresses repeat reminders for that day.

```sh
python unskip.py partial 1
python unskip.py skip 1 --date 2026-12-26
python unskip.py undo 1
python unskip.py review
```

## Privacy and scope

Data lives in `~/.unskip` as local, unencrypted SQLite. To isolate a trial, set `UNSKIP_HOME` to the same private temporary directory in both terminals. The shell adapter discards stdin and updates an empty timestamp file. Only the viewer and CLI read the plans. No model or network connection is required.

Claude Code 2.1.352 ran the adapter from a temporary Stop hook and produced an empty signal file. Codex CLI 0.179.0 completed a test turn without a signal. Codex requires review of new hook definitions through [its hooks interface](https://learn.chatgpt.com/docs/hooks). Codex delivery and model-input isolation remain unverified. Automatic installation and adaptive reviews are planned. See the [product plan](docs/resolution-reminders.md).

## Verify

```sh
python -m unittest discover -s tests -v
```
