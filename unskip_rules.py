"""Shared plan validation, storage and contextual reminder selection."""
from datetime import date, timedelta
import re

import unskip_activities as activities
from unskip_safety import allowed, screen
from unskip_schedule import normalize, store_schedule
from unskip_messages import MESSAGES, REVIEW, calendar_lines


def check_text(value, optional=False):
    value = value.strip()
    if not value and not optional:
        raise ValueError("Fill in the required fields.")
    if not value.isprintable() or len(value) > 500:
        raise ValueError("Use one line of plain text, up to 500 characters per field.")
    return value


def save_goals(db, goals):
    cleaned = list(dict.fromkeys(check_text(item) for item in goals if item.strip()))
    accepted = [goal for goal in cleaned if allowed(goal)]
    with db:
        db.executemany("""
            INSERT INTO resolutions(goal) SELECT ?
            WHERE NOT EXISTS (SELECT 1 FROM resolutions WHERE goal=? AND plan IS NULL)
        """, [(item, item) for item in accepted])
    return len(cleaned) - len(accepted)


DURATION = re.compile(
    r"\b(\d{1,6}(?:\.\d+)?)\s*(hours?|hrs?|h|minutes?|mins?|m)\b"
    r"(?:\s*(?:and\s+)?(\d{1,3})\s*(?:minutes?|mins?|m)\b)?", re.I
)
QUANTITY = re.compile(r"(?<![\w.,])(\d{1,3}(?:,\d{3}){1,2}|\d{1,9})\s+([a-z]+)\b", re.I)


def duration(text):
    match = DURATION.search(text)
    if not match:
        return None
    amount, unit, extra = match.groups()
    if unit.casefold().startswith("h"):
        return float(amount) * 60 + int(extra or 0)
    # A single m can also mean metres.
    return None if unit.casefold() == "m" else float(amount)


def quantity(text):
    for match in QUANTITY.finditer(text):
        unit = match[2].lower().removesuffix("s")
        if unit not in {"day", "week", "month", "year", "of", "per", "a", "an", "to", "in"}:
            return int(match[1].replace(",", "")), unit
    return None


def pace_warning(goal, action):
    target = quantity(goal)
    step = quantity(action)
    period = re.search(r"\bin\s+(\d{1,4})\s+(days?|weeks?)\b", goal, re.I)
    if not target or not step or target[1] != step[1] or not period:
        return None
    days = int(period[1]) * (7 if period[2].lower().startswith("week") else 1)
    if not days:
        raise ValueError("Allow at least one day for this goal.")
    if days * step[0] < target[0]:
        return (f"At {step[0]} per day for {days} days you would reach {step[0] * days} "
                f"of {target[0]}. Would you change the daily action or the deadline?")


def review_question(today, full, partial, skipped, count):
    if full + partial + skipped == 0:
        return None
    if skipped >= 2:
        topics = ("recovery", "environment", "motivation")
    elif partial > full:
        topics = ("expectations", "all_or_nothing")
    elif count > 2 and skipped:
        topics = ("overload", "conviction")
    else:
        topics = ("reward", "process", "feedback")
    return REVIEW[topics[today.toordinal() // 7 % len(topics)]]


def validate_action(action):
    screen(action)
    minutes = duration(" ".join(action.casefold().split()))
    if minutes is not None and not 0 < minutes < 1440:
        raise ValueError("Choose a daily action longer than zero and shorter than 24 hours.")


def assess(db, key, reason, action, fallback, start, begins="", weekdays="daily", annual=""):
    row = db.execute("SELECT goal FROM resolutions WHERE id=? AND plan IS NULL", (key,)).fetchone()
    if not row:
        raise ValueError("Choose a saved resolution that is still pending.")
    goal = row[0]
    check_text(reason, optional=True)
    check_text(action)
    check_text(fallback)
    screen(goal, reason)
    for step in (action, fallback):
        validate_action(step)
    if action.casefold() == fallback.casefold():
        raise ValueError("Choose a smaller action for difficult days.")
    _, days, _ = normalize(start, begins, weekdays, annual)
    main_time, short_time = duration(action), duration(fallback)
    if main_time and short_time and short_time >= main_time:
        raise ValueError("The fallback takes at least as long as the daily action. Shorten it.")
    main_size, short_size = quantity(action), quantity(fallback)
    warnings = []
    if main_size and short_size and main_size[1] == short_size[1] and short_size[0] >= main_size[0]:
        warnings.append("The fallback asks for at least as much. Could you reduce the amount?")
    pace = pace_warning(goal, action)
    if pace and days == "daily" and start:
        warnings.append(pace)
    if start and main_time and main_time + int(start[:2]) * 60 + int(start[3:]) > 1440:
        warnings.append("This session would run past midnight. Does that fit your schedule?")
    conflicts = db.execute("SELECT COUNT(*) FROM plans WHERE start=?", (start,)).fetchone()[0]
    if start and conflicts:
        warnings.append(f"You already have {conflicts} commitment(s) at this time.")
    if goal.casefold().strip(" .!?") == action.casefold().strip(" .!?"):
        warnings.append("What is one small action you could take toward this goal?")
    return goal, warnings


def activate(db, key, reason, action, fallback, start, begins="", weekdays="daily", annual="", *, targets=None):
    with db:
        db.execute("BEGIN IMMEDIATE")
        assess(db, key, reason, action, fallback, start, begins, weekdays, annual)
        return save_plan(db, key, reason, action, fallback, start, begins, weekdays, annual,
                         targets=targets)


def save_plan(db, key, reason, action, fallback, start, begins, weekdays, annual, *, targets=None):
    # The caller holds a write transaction and has validated the pending goal.
    plan = db.execute("INSERT INTO plans(title,start) VALUES (?,?)", (action, start)).lastrowid
    db.execute("""UPDATE resolutions SET plan=?, reason=?, fallback=?, created=?
                  WHERE id=?""", (plan, reason, fallback, date.today().isoformat(), key))
    store_schedule(db, plan, normalize(start, begins, weekdays, annual))
    activities.attach(db, plan, targets)
    return plan


def pick_message(db, today, groups):
    """Pick the least recently displayed eligible line across the given groups."""
    cutoff = (today - timedelta(days=30)).isoformat()
    used = {}
    for line, last_used in db.execute("SELECT message, last_used FROM message_history"):
        # Earlier versions stored the source citation as part of the message.
        key = line.partition(" — English proverb (Preston #")[0]
        used[key] = max(last_used, used.get(key, ""))
    lines = (line for group in groups for line in
             (calendar_lines(today) if group == "calendar" else MESSAGES[group]))
    message = min((line for line in lines if used.get(line, "") <= cutoff),
                  key=lambda line: used.get(line, ""), default=None)
    if message:
        db.execute("INSERT OR REPLACE INTO message_history VALUES (?, ?)", (message, today.isoformat()))
    return message


def reminder(db, plan, action, today):
    row = db.execute("""SELECT fallback, COALESCE(s.begins, r.created)
                        FROM resolutions r LEFT JOIN schedules s ON r.plan=s.plan
                        WHERE r.plan=?""", (plan,)).fetchone()
    if not row:
        return action
    fallback, begins = row
    if begins == today.isoformat():
        return f"{action} · Smaller option: {fallback}"
    recent = db.execute("""SELECT day,state FROM days WHERE plan=? AND day>=? AND day<?
                           AND state IN ('done','partial','skipped') ORDER BY day DESC LIMIT 3""",
                        (plan, begins, today.isoformat())).fetchall()
    age = (today - date.fromisoformat(recent[0][0])).days if recent else None
    yesterday = recent[0][1] if age == 1 else None
    if yesterday in ("partial", "skipped"):
        groups = [yesterday]
    elif age and age >= 14 and age % 7 == 0:
        groups = ["returning", "reflection"]
    elif yesterday == "done" and len(recent) == 3 and all(state == "done" for _, state in recent):
        groups = ["momentum", "done"]
    elif yesterday:
        groups = ["done"]
    else:
        # No log is not a miss. Use general copy, including for weekly reminders.
        general = ["proverb", "reflection", "action", "humour"]
        slot = (today.toordinal() + plan) % len(general)
        groups = general[slot:] + general[:slot]
    # Give seasonal copy a turn without displacing recovery messages.
    if yesterday == "done" and today.day % 5 == 0:
        groups.insert(0, "proverb")
    if (not yesterday and calendar_lines(today)
            and (today.day <= 3 or today.weekday() == 0 or today.day % 4 == 1)):
        groups.insert(0, "calendar")
    message = pick_message(db, today, groups)
    text = f"{action} · {message}" if message else action
    if yesterday == "skipped":
        text += f" Smaller option: {fallback}"
    return text
