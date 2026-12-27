# Unskip

A local reminder for the promises you make to yourself. Tell your coding agent what you want to do, choose a smaller step for difficult days, and see a reminder when a turn finishes.

Unskip works without Obsidian, a vault, a memory plugin or an account. Standalone setup uses Python 3.11+ and its standard library. Plans and logs go to `~/.unskip/plans.sqlite` by default. Use `UNSKIP_HOME` to choose another local folder. An agent's own conversation history, memory settings and external hooks are controlled by that agent. Use standalone setup to keep the plan out of an agent conversation.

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
2. Choose a first step. Save it quietly, schedule a check-in on selected days, or start in a later month. A clear request to save is enough.
3. Keep working. The first eligible turn ending after the chosen time can show a reminder like **Unskip [1] Read 10 pages · Smaller option: Read one page**.
4. Ask the skill to record a full, partial or skipped day by ID. Try `/unskip review 1` in Claude or `$unskip review 1` in Codex.

Routine delivery runs a local Python command with no model request. It returns only a UI message when due. It sends no additional model context and never opens transcript files. Skill metadata may still be listed by the client. Explicit conversations use your agent and include the details you share. The action and fallback can appear on screen or in client event logs. Keep sensitive content out of those fields.

Plans live in local, unencrypted SQLite under `~/.unskip`. Both clients share the daily claim, so a plan can appear once per local day. A claim is recorded before display. A closed session or dropped UI event can therefore lose a reminder. A displayed reminder counts as done only after you log it.

## Timing is optional

“Let me find my own time” saves a track-only commitment when you ask to save it. A blank time has the same effect in the browser and terminal. If today's reminder time has passed, the next eligible day is used. Older plans retain their existing schedules.

Examples for changing an existing plan from the checkout (substitute your own plan ID):

```sh
python unskip.py schedule 1 --quiet
python unskip.py schedule 2 --at 18:00 --days mon,tue,thu,sat --annual 200
python unskip.py schedule 3 --at 21:00 --days sun --from 2027-07-01
python unskip.py review 2
```

Reminder days control notices only. You can log a visit on any day. Annual targets count distinct days marked done in the calendar year. A rest day needs no entry. Schedule changes preserve history. Omitted weekdays keep the existing cadence. Use `--days daily` to return to every day.

For year planning, December defaults to the coming year. Explicit years take precedence. The terminal shows a colour year banner on compatible displays. Set `NO_COLOR=1` for plain text. Dictation uses your device's voice input.

## Vague and mixed wish lists

Start with a rough idea in your own words. The skill looks for shared effort, meaningful ambiguity, and a small step you can control. It asks about the missing detail that would most affect the decision. If an outcome depends on an external organisation, it should establish which route you mean before explaining requirements.

The skill reviews intent and consequences during conversation. Local screening also checks individual goals, reasons, actions and fallback text before activation and again before reminders. Flagged list items are left out while other goals remain available. Existing flagged plans keep their data and are excluded from reminders and coaching. The local checks recognise a limited set of English and Hindi phrases. They can flag benign language or miss harmful intent, especially across languages or fields. No external classifier runs in the background.

## Remove

```sh
python install.py both --uninstall
```

Restart the clients. This removes the managed skills, hooks and unchanged Unskip spinner settings. Your local history stays available. The installer stops on unmanaged skills, locally modified skill files or unsupported settings formats. For an existing manually copied skill, move that directory aside before installing.

## Standalone use

The CLI and browser work without installing agent integrations. Use `python unskip.py watch --scheduled` in a separate terminal for time-based reminders. The optional signal viewer, `python unskip.py watch`, listens for the standalone `turn-ended.sh` adapter. Installed clients deliver reminders directly and need no viewer. Use a single delivery mode to avoid competing for the same reminder.

## Set up a resolution

Run `python unskip.py web` to open the browser on a temporary loopback port. Use `--no-open` to print the address instead. Stop setup with Ctrl+C when finished. Standalone delivery requires a running viewer.

Use `python unskip.py init` in the terminal to paste a list, choose a goal, a flexible action and an optional fallback. Leave the list blank on a later run to choose from saved goals. Declining activation retains the goal. Both setup paths check overlapping times, identical fallback wording, daily durations over 24 hours and explicit risk patterns. Review the plan yourself before activating it.

For plans with explicit quantities, setup compares daily pace against targets such as “Read 200 pages in 2 weeks”. It checks fallback duration and flags sessions that run past midnight. Local pace checks use matching quantity labels and explicit day or week intervals.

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
