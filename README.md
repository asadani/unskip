# Unskip

A local reminder for the promises you make to yourself. Tell your coding agent what you want to do, choose a smaller step for difficult days, and see a reminder when a turn finishes.

## Install from this checkout

For macOS with Python 3.11 or later, run one command from the repository root. Choose `claude`, `codex` or `both`.

```sh
python install.py both
```

Restart the client. Open `/hooks`, review the Unskip Stop command and approve it in clients that require trust. Codex skips untrusted hooks. The installer uses the Python interpreter that ran setup, so keep that interpreter available. It copies the skill and runtime into the user skills directory. Rerun the same command after updating the checkout.

| Client | Invoke | User files with default settings |
| --- | --- | --- |
| Claude Code | `/unskip` | `~/.claude/skills/unskip`, `~/.claude/settings.json` |
| Codex CLI | `$unskip` | `~/.agents/skills/unskip`, `~/.codex/hooks.json` |

The installer adds one Stop handler per client. Claude also gets six playful phrases in its spinner rotation, including “Compiling good intentions”. Existing custom spinner lists take precedence. These phrases are generic and can appear at any time.

## First conversation

1. Invoke the skill and share a goal, for example “Read 12 books this year.”
2. Choose a daily action, a local start time and a fallback. The skill checks a preview. Confirm to activate it.
3. Keep working. The first eligible turn ending after the chosen time can show a reminder like **Unskip [1] Read 10 pages · Smaller option: Read one page**.
4. Ask the skill to record a full, partial or skipped day by ID. Try `/unskip review 1` in Claude or `$unskip review 1` in Codex.

Routine delivery runs a local Python command with no model request. It returns only a UI message when due. It sends no additional model context and never opens transcript files. Skill metadata may still be listed by the client. Explicit conversations use your agent and include the details you share. The action and fallback can appear on screen or in client event logs. Keep sensitive content out of those fields.

Plans live in local, unencrypted SQLite under `~/.unskip`. Both clients share the daily claim, so a plan can appear once per local day. A claim is recorded before display. A closed session or dropped UI event can therefore lose a reminder. A displayed reminder counts as done only after you log it.

## Remove

```sh
python install.py both --uninstall
```

Restart the clients. This removes the managed skills, hooks and unchanged Unskip spinner settings. Your local history stays available. The installer stops on unmanaged skills, locally modified skill files or unsupported settings formats. For an existing manually copied skill, move that directory aside before installing.

## Standalone use

The CLI and browser work without installing agent integrations. Use `python unskip.py watch --scheduled` in a separate terminal for time-based reminders. The optional signal viewer, `python unskip.py watch`, listens for the standalone `turn-ended.sh` adapter. Installed clients deliver reminders directly and need no viewer. Use a single delivery mode to avoid competing for the same reminder.

## Set up a resolution

Run `python unskip.py web` to open the browser on a temporary loopback port. Use `--no-open` to print the address instead. Stop setup with Ctrl+C when finished. Standalone delivery requires a running viewer.

Use `python unskip.py init` in the terminal to paste a list, choose one goal and review a daily action and a smaller fallback. Leave the list blank on a later run to choose from saved goals. Declining activation retains the goal. Both setup paths check overlapping times, identical fallback wording, daily durations over 24 hours and a limited set of explicit harmful phrases. These English rules can miss intent or misread context. Review the plan yourself before activating it.

For plans with explicit quantities, setup compares daily pace against targets such as “Read 200 pages in 2 weeks”. It checks fallback duration and flags sessions that run past midnight. Local parsing recognises a limited set of English units.

The viewer adds a smaller option on the activation day. It selects from 90 short messages using yesterday's logged outcome, including a fallback after a skip. Each message has a 30-day cooldown across all plans. A missing log or exhausted pool produces a plain reminder. Quick reminders created with `add` stay plain.

Use the plan ID from `status` to update a day. The most recent entry replaces the previous outcome. Undo clears the recorded outcome and suppresses repeat reminders for that day.

```sh
python unskip.py partial 1
python unskip.py skip 1 --date 2026-12-26
python unskip.py undo 1
python unskip.py review
```

Run `python unskip.py review 1` to limit output to plan 1. Reviews draw from ten questions based on recorded activity. Empty logs receive no interpretation.

## Verification

A live Claude Code check returned the reminder as an informational event alongside a separate assistant answer. Codex event delivery has been tested with simulated input only. See [Codex hook trust](https://learn.chatgpt.com/docs/hooks) and the [product plan](docs/resolution-reminders.md). Use a separate `UNSKIP_HOME` directory for test data.

```sh
python -m unittest discover -s tests -v
```
