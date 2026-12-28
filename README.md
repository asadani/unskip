# ![Unskip — Life gets busy. Unskip your resolutions.](docs/media/unskip-banner.png)

**You didn’t give up on your resolutions. One busy week just turned into three.**

Unskip helps you keep your resolutions by bringing them back into view at a natural break in your work. When Claude Code, Codex CLI or Antigravity CLI finishes a turn, you can get a reminder and a smaller step for busy days. Writing a book? On a packed day, one paragraph still counts.

[Install Unskip](#install-from-this-checkout) · [Use without an agent](#standalone-use) · [Watch the 20-second demo (MP4)](docs/media/unskip-demo.mp4)

[![Unskip demo. A developer schedules a 6 pm walk. After the tests pass, Unskip offers a 20-minute walk or a five-minute fallback. The developer logs the shorter walk as partial.](docs/media/unskip-demo.gif)](docs/media/unskip-demo.mp4)

*Illustrated Claude Code session using real Unskip output and a fictional plan. The clock is accelerated. Your terminal’s styling may differ.*

## Install from this checkout

For macOS with Python 3.11 or later, run one command from the repository root. Choose `claude`, `codex`, `antigravity`, `both` (Claude and Codex) or `all` (all three).

```sh
python install.py both
```

The installer checks for `claude`, `codex`, and `agy` on your shell's `PATH`. It skips missing clients, even when you name one directly. It never installs the coding agents themselves. If none are available, it exits successfully without changing any client configuration. You can still use `python unskip.py init` or `python unskip.py web`.

To configure a client before installing its CLI or when it lives outside `PATH`, run `python install.py claude --mode immersive --force`. This bypasses only detection. A configuration error leaves other clients free to install and produces exit code 1 after the summary. Uninstall works even after removing a CLI.

Restart the client. For Claude and Codex, open `/hooks`, review the Unskip Stop command and approve it in clients that require trust. Codex skips untrusted hooks. The installer uses the Python interpreter that ran setup, so keep that interpreter available. It copies the skill and runtime into the user skills directory. After updating this checkout, rerun the installer for your clients and restart them.

| Client | Invoke | User files with default settings |
| --- | --- | --- |
| Claude Code | `/unskip` | `~/.claude/skills/unskip`, `~/.claude/settings.json` |
| Codex CLI | `$unskip` | `~/.agents/skills/unskip`, `~/.codex/hooks.json` |
| Antigravity CLI | `/unskip` | `~/.gemini/config/skills/unskip`, `~/.gemini/antigravity-cli/settings.json` |

### How each client invokes Unskip

All three clients use the same [SKILL.md](skills/unskip/SKILL.md). Run the installer to apply the client-specific settings.

- **[Claude Code](https://code.claude.com/docs/en/skills)** — The installer adds `disable-model-invocation: true` to the installed skill. Start with `/unskip`.
- **[Codex](https://developers.openai.com/codex/skills/)** — Only Codex receives [agents/openai.yaml](skills/unskip/agents/openai.yaml). It supplies the display name, tagline and suggested prompt. The setting `allow_implicit_invocation: false` keeps invocation explicit via `$unskip`.
- **[Antigravity](https://antigravity.google/docs/skills/)** — Use `/unskip`. Antigravity can also load matching skills automatically. Unskip's instructions tell it to leave unrelated tasks alone. The client can still load the skill before it reads that instruction.

Scheduled reminders run separately through a local hook or status line. You can receive them without opening the skill.

## Display modes

Run the installer again to switch. With no mode specified, upgrades retain the selected mode. Fresh installs default to subtle for Claude and Antigravity, and reminders only for Codex.

```sh
python install.py claude --mode immersive
python install.py codex --mode subtle
python install.py antigravity --mode immersive
```

| Mode | Claude Code | Codex CLI | Antigravity CLI |
| --- | --- | --- | --- |
| `subtle` | Adds phrases and tips to the rotation where no custom list exists | Up to one general tip per local day | Rotating phrases while working |
| `immersive` | Replaces built-in spinner verbs and tips with Unskip content | Up to three general tips per day, at least two hours apart | Alternates phrases and tips while working |
| `reminders-only` | Restores your original spinner settings | Due reminders only | No working text |

All modes deliver eligible reminders. Static phrases and tips are generic. They never mention private plan data. The collection contains 36 spinner phrases and 24 tips. Use `python install.py claude --mode reminders-only` to turn off Unskip’s spinner changes while keeping Claude reminders.

- [Claude spinner settings](https://code.claude.com/docs/en/settings-reference#spinnerverbs) control rotation. Timing and visibility depend on Claude. Immersive mode enables tips and saves the previous settings for restoration. Restart Claude after changes.
- [Codex Stop hooks](https://learn.chatgpt.com/docs/hooks) display messages as UI warnings. A due reminder takes precedence over a tip. Review changed commands in `/hooks` after changing modes. Codex controls its own spinner.
- [Antigravity status lines](https://antigravity.google/docs/cli/statusline/) update on client events. Working text changes in 30-second slots. Reminders appear at the first eligible idle update with a conversation ID. Repeat updates in the same session retain the notice for up to two minutes or until logged. The installer keeps the built-in status line visible and stops if a custom command already occupies that slot. The [skill](https://antigravity.google/docs/skills/) uses the shared Antigravity skill folder. Status line delivery is CLI-specific.

## First conversation

1. Invoke the skill and share a goal, for example “Read 12 books this year.”
2. Choose a first step. Save it quietly, schedule a check-in on selected days, or start in a later month. A clear request to save is enough.
3. Keep working. The first eligible turn ending after the chosen time can show a reminder like **Unskip [1] Read 10 pages · Smaller option: Read one page**.
4. Ask the skill to record a full, partial or skipped day by ID. Try `/unskip review 1` in Claude or `$unskip review 1` in Codex.

Routine delivery runs a local Python command with no model request. It emits display text, never opens transcript files and supplies no additional model context. Skill metadata may still be listed by the client. Explicit conversations use your agent and include the details you share. The action and fallback can appear on screen or in client event logs. Keep sensitive content out of those fields.

Plans live in local, unencrypted SQLite under `~/.unskip`. All three clients and the standalone viewer share one reminder per plan per local day. A claim is recorded before display. A closed session or dropped UI event can therefore lose a reminder. A displayed reminder counts as done only after you log it.

## Timing is optional

“Let me find my own time” saves a track-only commitment when you ask to save it. A blank time has the same effect in the browser and terminal. If today's reminder time has passed, the next eligible day is used. Older plans retain their existing schedules.

Examples for changing an existing plan from the checkout (substitute your own plan ID):

```sh
python unskip.py schedule 1 --quiet
python unskip.py schedule 2 --at 18:00 --days mon,tue,thu,sat --annual 200
python unskip.py schedule 3 --at 21:00 --days sun --from 2027-07-01
python unskip.py review 2
```

Reminder days control notices only. You can log a visit on any day from the agreed start through today. By default, annual targets count distinct days marked done in the calendar year. For separate goals within one plan, use [independent activities](#counting-independent-activities). A rest day needs no entry. Schedule changes preserve history. Omitted weekdays keep the existing cadence. Use `--days daily` to return to every day.

For annual targets, December defaults to January 1 of the coming year. Otherwise January 1 of the current year applies. You can start today or choose a different date. A January 5 signup can record actual January 1–4 progress. Blank days stay unknown. Future commitments are upcoming and have no score until they start. Changing the reminder clock leaves the tracking date intact. The terminal shows a colour year banner on compatible displays. Set `NO_COLOR=1` for plain text. Dictation uses your device's voice input.

## Counting independent activities

For one gym visit **and** one yoga session each week, tell the skill to count them separately. Both can earn credit on the same day. For one session of **either**, keep the usual day count. Choose separate plans for different reminder schedules.

Use `python unskip.py init --activities 'Gym=52,Yoga=52'` or the optional activities field in browser setup. The skill accepts `"activities":"Gym=52,Yoga=52"` in plan JSON. Leave the single annual target blank. Each activity has its own target of 1–366 completed days per calendar year. These are annual totals, without weekly quotas.

For an **existing** plan, check its ID first. The following example assumes plan 1 has a 104-day target and no activity names yet.

```sh
python unskip.py status
python unskip.py activities 1 'Gym=52,Yoga=52'
python unskip.py done 1 Gym Yoga
python unskip.py review 1
python unskip.py undo 1 Yoga
```

Each name counts once per local day. Repeating a log updates that activity only. Partial sessions and skips appear in the weekly review without increasing the annual count. Extra sessions in one activity cannot cover another. The plan retains a single reminder and schedule.

When converting a plan, targets must add up to its existing annual goal. Earlier completed days remain separate and unnamed. Dates with old outcomes are protected from reassignment. To revise targets, repeat the activities command with the same names and new numbers. Choose names without commas or equal signs.

## Vague and mixed wish lists

Start with a rough idea in your own words. The skill looks for shared effort, meaningful ambiguity, and a small step you can control. It asks about the missing detail that would most affect the decision. If an outcome depends on an external organisation, it should establish which route you mean before explaining requirements.

The skill reviews intent and consequences during conversation. Local screening also checks individual goals, reasons, actions and fallback text before activation and again before reminders. Flagged list items are left out while other goals remain available. Existing flagged plans keep their data and are excluded from reminders and coaching. The local checks recognise a limited set of English and Hindi phrases. They can flag benign language or miss harmful intent, especially across languages or fields. No external classifier runs in the background.

## Remove

```sh
python install.py both --uninstall
```

Use `python install.py antigravity --uninstall` for Antigravity or `python install.py all --uninstall` for all three. Restart the clients. Removal restores managed display settings that have not been edited since installation. Your local history stays available. The installer reports an error for an unmanaged skill, modified skill files or an unsupported settings format, then continues with other selected clients. For an existing manually copied skill, move that directory aside before installing.

## Standalone use

Unskip works without Obsidian, a vault, a memory plugin or an account. Standalone setup uses Python 3.11+ and its standard library. Plans and logs go to `~/.unskip/plans.sqlite` by default. Use `UNSKIP_HOME` to choose another local folder. An agent's own conversation history, memory settings and external hooks are controlled by that agent. Use standalone setup to keep the plan out of an agent conversation.

Run `python unskip.py web` to open the browser on a temporary loopback port. Use `--no-open` to print the address instead. Stop setup with Ctrl+C when finished. The browser handles setup only.

Use `python unskip.py init` in the terminal to paste a list, choose a goal, a flexible action and an optional fallback. Leave the list blank on a later run to choose from saved goals. Declining activation retains the goal. Both setup paths check overlapping times, identical fallback wording, daily durations of 24 hours or more and explicit risk patterns. Review the plan yourself before activating it.

For daily timed plans with explicit quantities, setup compares daily pace against targets such as “Read 200 pages in 2 weeks”. It checks fallback duration and flags sessions that run past midnight. Local pace checks use matching quantity labels and explicit day or week intervals.

For timed reminders, leave `python unskip.py watch --scheduled` running in another terminal. For event-based delivery, run `python unskip.py watch` and have your own adapter call `sh turn-ended.sh` after each turn. Installed clients deliver reminders directly and need no viewer. Choose one delivery mode.

## Quotes and contextual messages

Ask the skill for a quote, or run one of these commands locally, even without a plan.

```sh
python unskip.py quote
python unskip.py quote reflection
python unskip.py quote action
python unskip.py quote humour
python unskip.py quote calendar
```

Unskip has 500 contextual messages, including 75 traditional English proverbs. See [Credits](CREDITS.md) for sources.

Scheduled resolution reminders show the smaller option on the start date. Later reminders use recent outcomes, gaps in logging and the local calendar. A skip logged yesterday brings back the smaller option. Missing logs never count as skips. Calendar prompts cover January, midyear, December, month openings and Mondays. On other days the calendar command may have no matching line.

Each line has a shared 30-day cooldown across plans and on-demand requests. Tracking-only plans stay silent. Quick reminders created with `add` stay plain. No network connection or model call is needed to select a message.

## Logging and review

For a single activity, use the plan ID from `python unskip.py status` to update a day. The most recent entry replaces the previous outcome. Undo clears the recorded outcome and suppresses repeat reminders for that day.

```sh
python unskip.py done 1
python unskip.py partial 1
python unskip.py skip 1
python unskip.py undo 1
python unskip.py review
```

Use `--date YYYY-MM-DD` after a log command to backfill a day from the tracking start through today. Run `python unskip.py review 1` to see the last seven days and any annual progress for plan 1. Reviews draw from ten questions based on recorded activity. Empty logs receive no interpretation.

## Verification

A live Claude Code check returned the reminder as an informational event alongside a separate assistant answer. Codex Stop events and Antigravity status line updates have been tested with simulated input. Live visual rendering is unverified. See [Codex hook trust](https://learn.chatgpt.com/docs/hooks) and the [product plan](docs/resolution-reminders.md). Use a separate `UNSKIP_HOME` directory for test data.

```sh
python -m unittest discover -s tests -v
```

## License

[MIT](LICENSE). See [Credits](CREDITS.md) for the sources of the proverbs and artwork.
