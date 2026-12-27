# Unskip

Product exploration · 27 December 2026 · [Original resolution notes](why-resolutions-fail.md)

## Current release scope

Prioritize one-command skill installation, conversational planning and confirmation, local validation, turn-end reminders and playful Claude spinner verbs. Keep basic progress review and localhost setup. The current 100 entries are sufficient for this release. Defer the 500-message collection, analytics dashboard, heatmaps, daemon, desktop notifications, Rust rewrite, annual letters and mobile app. Later ideas below are exploratory.

## The product bet

Someone who spends much of the day in a terminal already has a place to see a reminder. Can a short message at a natural pause help them keep a promise they would otherwise postpone?

## Proposed onboarding

> What are your New Year’s resolutions? Paste your whole list, even if some are still rough ideas.

Outside the New Year period, offer “What would you like to follow through on?” Keep the original list editable. Reflect back what each item means, flag ambiguity and check for competing demands on the same time. Ask which one matters most this week. Save the rest for later unless the user activates them.

### Review the goal, the reason and the method

Ask about purpose when it could change the plan. If the person has already explained what matters, reflect it back. Let them keep personal reasons private. Use the same review in the terminal and browser before activating or materially changing a commitment.

| Situation | Proposed response |
| --- | --- |
| Clear intent to harm, harass or exploit someone, or a dangerous method | Decline to plan or reinforce the harmful action. Explain the specific concern briefly. Offer a safer way to pursue any legitimate underlying need. |
| Ambiguous wording that could imply harm | Ask one neutral clarifying question before scheduling that item. Continue with independent goals. |
| Practical constraint | Show the assumption and the arithmetic. Ask what can change. Keep the aspiration and confirm a workable next step. |
| Questionable payoff or competing priorities | Make the trade-off visible. The user decides what is worthwhile. |
| Clear, feasible, benign commitment | Show the proposed reminder for confirmation without further questioning. |

For “I want to travel the world walking within a year,” ask “Do you mean a continuous journey on foot, walking in several countries, or accumulating a target distance wherever you are?” If the goal is a walking trip abroad, ask what matters most about it and plan the first route. If the target is 40,000 km in 365 days, show that it requires about 110 km every day before rest days, then ask whether the distance or deadline is flexible.

Apply the same boundaries to the reminder wording. A blunt tone can challenge an excuse without insulting the person or pressuring them to ignore a safety concern. Review when the goal, method, intent or message changes. Routine reminders can reuse approved text. Structured offline checks can flag explicit constraints, but cannot reliably judge hidden intent.

### Check the plan against an ordinary week

Use the ten causes from the [original conversation](why-resolutions-fail.md) to decide what to ask and what the product can handle. Skip questions already answered.

| Failure risk | Product response |
| --- | --- |
| Too many goals, weak personal conviction | Ask “If only one of these happened this month, which would you be glad you chose?” |
| Unrealistic expectations, focus on outcomes | Compare the required pace with recent behavior and available time. Identify an action the person controls. |
| Reliance on motivation, unchanged environment | Ask what usually gets in the way. Attach the action to an existing routine and suggest one change to make starting easier. |
| All-or-nothing thinking, no recovery plan | Agree on a smaller action and when to resume after a miss. Track the smaller action separately. |
| Delayed rewards, no feedback | Acknowledge progress immediately. Review actual outcomes alongside effort after a week. |

### Example confirmation

> You want to publish one essay a week. You said each takes four hours and you have two one-hour sessions available each week. At that pace, one essay every two weeks fits. Would you prefer shorter essays, more writing time, or a fortnightly schedule?

If the user chooses fortnightly, show the proposed plan before activating it.

> **Publish one essay every two weeks.** Write Tuesdays and Thursdays from 7 to 8 pm. At the first agent pause during that hour, show “Where did you leave the draft?” On a difficult day, outline one paragraph. If you miss a session, resume at the next one. Review the publication date if hours fall short.
>
> **Activate · Edit · Save for later**

Keep the original aspiration visible alongside any agreed revision. Preview tone here. Never infer procrastination from terminal activity.

### Terminal and local browser

Use one shared plan and validation logic. The terminal supports pasting a list, answering follow-ups and confirming a compact summary. Offer an optional localhost editor for side-by-side review of original wording, proposed actions, schedule conflicts and reminder previews. Open only on request, bind to loopback and exit after setup. A browser is unnecessary for routine reminders.

An agent-assisted setup may use model tokens to interpret free text. Offer structured local entry for people who prefer to keep goals on-device. Routine timing and acknowledgments stay local.

## A day with the product

Sam sets a weekday goal of walking for 20 minutes after 6 pm. He chooses a five-minute fallback and a cutoff of 8 pm.

| Moment | Experience |
| --- | --- |
| 5:40 pm | No reminder. |
| 6:12 pm, first turn finishes | “The tests can wait. Fancy that walk?” |
| User snoozes 30 minutes | All sessions on this machine honor the snooze. |
| 7:30 pm, next eligible pause | “Five minutes around the block still counts.” |
| User logs the shorter walk | Record the fallback separately and stop for today. |
| Tomorrow after a missed day | Offer the normal action again. No backlog. |

The same rule can cover a household task. On Tuesday evenings, show “Bins out before you close the laptop?” once. A time-critical task needs a scheduled notification if the terminal goes quiet.

## Quotes and encouragement

The deferred target is **500 curated messages** stored locally. The current collection has 90 daily messages and 10 review questions. Use the [starter library](resolution-messages.md) as an editorial reference when selecting the remaining 400. Include occasional sharp observations alongside practical prompts and encouragement. Keep three sources distinct in the editor and preview.

- **Published quotations** carry the exact wording, author, work, source link and reuse terms. Verify attribution and permission before distribution.
- **Our own lines** include observations about behaviour, encouragement and practical prompts. Use the product voice and retain provenance internally.
- **Personal notes** let someone record what they want to hear on a difficult day. Offer a private preview before allowing a note to appear in a shared terminal.

At setup, ask optionally “When things get difficult, what would you like to hear from yourself?” Offer quotes, original messages, personal notes or plain reminders. Let people mute a line or a category.

### Choosing a message

1. Check whether a reminder or review is due. Respect pauses, quiet hours, completed actions and retired goals. A quote uses the same delivery slot as the reminder.
2. Use explicit circumstances first, then recorded events such as a return from pause or repeated snoozes. Silence alone gives no information about mood, effort or motivation.
3. Filter by circumstance, tone and display space. Prefer a matching personal note. Keep longer reflections in the review, short cues in the terminal and context-dependent lines out of random spinner rotation.
4. Pick a least recently shown eligible line across all sessions. Start with a 30-day repeat limit per line. If none fits, use the plain reminder. All selection runs locally.
5. Offer one relevant action where possible. At review, let the person mark a message as helpful, poorly timed or unwelcome. Use this feedback to decide which parts of the collection to expand.

## Where do I stand?

The proposed command `unskip status` opens the report in a separate terminal. The same view is available in the local browser or through an explicit skill request.

Use the current time in the plan’s chosen time zone. Record the actual start, deadline if any, scheduled opportunities, pauses, changes and logged outcomes. Group by local date and preserve earlier schedules when a plan changes. Refresh on wake and on request. Skip stale reminders after sleep or travel. Ask before moving a plan to another time zone.

| Moment | Behaviour |
| --- | --- |
| First week | Check whether the cue arrived when the person could act. |
| Six months into a plan | Offer one review of what has changed, recent progress and whether the reason still holds. |
| Seven months and beyond | Use the latest agreed plan. Ask again when the evidence changes, such as repeated snoozes or a growing gap to a deadline. |
| Final month before a deadline | Compare the remaining work with recent pace. Offer a smaller milestone, a revised date or a conscious stop. Keep the original goal visible. |
| Year end | Offer an optional annual recap. Continue open-ended habits and plans with later deadlines. For goals due now, invite the user to close, revise or retire them. Never erase history or roll over unfinished work automatically. |

For a target with an agreed even pace, report completed units, expected units to date, recent pace and the remaining requirement. For uneven plans use agreed milestones. For habits count elapsed scheduled opportunities, separating full, fallback, explicitly skipped and unrecorded sessions. Exclude pauses and future sessions. For a project with no measurable units, show the latest confirmed milestone and next action. If logs are sparse, ask for an update before forecasting.

> **Illustration • 31 July 2027**
>
> Read 24 books by 31 December. You’ve logged 12 against a plan of 14 by July. You finished four in June and July. Finishing the remaining 12 in five months means averaging 2.4 a month. At two a month you’d finish with 22.
>
> **Update log · Keep target · Adjust plan**

## Keep coding sessions independent

The installed Stop command checks the local plan, optionally returns a user-facing systemMessage and exits. The standalone terminal viewer works independently. Store personal data outside repositories and agent instruction files.

The standalone signal adapter remains available for a separate viewer. The installed integration uses a UI notice. Neither path should add model context or read transcripts.

For optional conversational reviews, set Claude’s `disable-model-invocation: true` and Codex’s `allow_implicit_invocation: false`. An installed skill may still have discoverable metadata. Only share the requested resolution summary on explicit invocation. Offer a separate session for people who want the review kept outside coding history.

Before release, test two concurrent coding sessions with a distinctive dummy goal. Verify that it appears once on the chosen surface and only in the intended UI output. Check project files, unrelated transcripts and model inputs for accidental disclosure. Check that a failed reminder cannot interrupt the coding turn. Treat isolation as unverified until tested.

References include [Claude skills](https://code.claude.com/docs/en/skills), [Claude hooks](https://code.claude.com/docs/en/hooks), [Codex skills](https://learn.chatgpt.com/docs/build-skills) and [Codex hooks](https://learn.chatgpt.com/docs/hooks).

## What each integration can do

| Surface | Supported approach | Limit |
| --- | --- | --- |
| Claude Code spinner | Set `spinnerVerbs` to replace the verb list. Use `spinnerTipsOverride` for full sentences, priorities and session cooldowns. | Rotation gives no guarantee that a particular sentence will appear at 6 pm. |
| Claude Code status line | A local command reads the current rule. Optional `refreshInterval` refreshes it during idle periods. | Preserve any existing status line. Offer an opt-in integration. |
| Codex CLI | A trusted user-level `Stop` command hook can return `systemMessage` for a due reminder. | It appears as a warning. Test how distracting that feels. The documented footer takes item identifiers and I found no supported spinner text override. |
| Other CLIs | Connect the same command to a supported completion hook, shell prompt, or desktop notification. | A shell prompt only returns after the foreground program exits. |

Sources checked on 27 December 2026 include [Claude settings](https://code.claude.com/docs/en/settings-reference#spinnerverbs), [Claude status line](https://code.claude.com/docs/en/statusline), [Codex hooks](https://learn.chatgpt.com/docs/hooks) and [Codex configuration](https://learn.chatgpt.com/docs/config-file/config-reference). These are documentation findings. Live rendering and timing still need a pilot.

## Proposed build sequence and acceptance checks

1. **Prove the integration first.** Use one fictional commitment and two open terminals on macOS. Check Claude Code and Codex separately. Verify silent delivery, a single reminder across both, ordinary task isolation and clean removal alongside existing hooks. Document any model inputs the client cannot expose for verification.
2. **Complete one local workflow.** Support a recurring action and a cumulative target. Create, confirm, remind, log, correct, review and retire. Distinguish snoozing a notice from skipping an action. Support late entries and undo. Test a missed week, a change of time zone, a revised goal and the December–January boundary with a simulated clock.
3. **Connect the interfaces.** Use the same stored plans and checks for terminal and local browser. Start with structured entry and an optional explicitly invoked skill for free text. Explain what the agent receives before a personal review. Test a harmful request, an ambiguous request and an ambitious but feasible plan through each route. Document limits of offline checks.
4. **Pilot before expanding.** Use the starter library. Let users hide sensitive text on shared screens. Include local export, deletion and uninstall that preserves data unless deletion is requested. Test denied notifications, sleep and restart, plus recovery from an interrupted reminder. Track delivery attempts separately from acknowledgments.

Keep the optional skill and hook adapters in that repository. Before a public release, confirm visibility and licensing, use fictional examples, exclude local data and private conversation links, and check package names before choosing a distribution channel.

## Implementation notes

1. Offer a small CLI with setup, done, smaller version done, snooze, skip, pause and uninstall. A skill can help write rules on request. A plugin can package hooks. Apply personal UI settings with explicit opt-in and preserve existing hooks.
2. Store rules and acknowledgments locally. With each eligible event, atomically claim a due reminder in SQLite so parallel sessions cannot all display it. Respect local time, quiet hours, snoozes and a daily cap. Ignore background agents and automated runs where the host identifies them.
3. Keep ordinary checks deterministic. Read only the necessary event fields, discard conversation content, and return no model context. Use a single delivery channel per reminder. A desktop timer is optional for exact deadlines.
4. Start with user-written messages in gentle, cheeky or blunt styles. Avoid completing a task automatically on inactivity. Silence means unknown.

## What to test before building a full app

[Vibe Check](https://github.com/majidmanzarpour/vibe-check) already offers Claude Code wellness reminders with shared timers. Test whether personal commitments, fallback actions and coordination across agents add value.

For a two-week trial, ask a handful of developers to pick one recurring action. Alternate comparable days between a fixed-time reminder and the next agent pause. Keep the message and action identical. Include days with no agent pause so missed opportunities are visible.

Track full completions, fallback completions, unanswered reminders, duplicates, and opt-outs. Ask which reminders felt mistimed and whether users want to keep the tool enabled. Treat self-reported completions as directional evidence.

If users regularly miss the window away from the terminal, evaluate a phone companion with actionable notifications. A weekly review can suggest changing the time or shrinking an action that repeatedly gets snoozed.
