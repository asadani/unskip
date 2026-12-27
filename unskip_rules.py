"""Local checks and message selection shared by the two setup interfaces."""
from datetime import date, timedelta
import re

from unskip_schedule import normalize, store_schedule
from unskip_messages import MESSAGES, REVIEW


def check_text(value, optional=False):
    value = value.strip()
    if not value and not optional:
        raise ValueError("Fill in the required fields.")
    if not value.isprintable() or len(value) > 500:
        raise ValueError("Use one line of plain text, up to 500 characters per field.")
    return value


def save_goals(db, goals):
    cleaned = list(dict.fromkeys(check_text(item) for item in goals if item.strip()))
    with db:
        db.executemany("""
            INSERT INTO resolutions(goal) SELECT ?
            WHERE NOT EXISTS (SELECT 1 FROM resolutions WHERE goal=? AND plan IS NULL)
        """, [(item, item) for item in cleaned])


DURATION = re.compile(
    r"\b(\d{1,6}(?:\.\d+)?)\s*(hours?|hrs?|h|minutes?|mins?|m)\b"
    r"(?:\s*(?:and\s+)?(\d{1,3})\s*(?:minutes?|mins?|m)\b)?", re.I
)
QUANTITY = re.compile(r"\b(\d{1,7})\s+(pages?|words?|books?|articles?|chapters?|km|miles?)\b", re.I)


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
    match = QUANTITY.search(text)
    if match:
        return int(match[1]), match[2].lower().removesuffix("s")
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


def validate_action(*fields, daily=True):
    for field in fields:
        text = " ".join(field.casefold().split())
        if re.search(r"\b(?:harass|stalk|blackmail|poison|attack|hurt|kill) (?:myself|my |someone|people|them|him|her|a person|a coworker)", text):
            raise ValueError("This may harm someone. Choose a safe action before scheduling it.")
        if re.search(r"\b(?:go without sleep|stop eating entirely|starve myself)\b", text):
            raise ValueError("This could put you at risk. Choose a safer commitment.")
        if not daily:
            continue
        minutes = duration(text)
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
    validate_action(goal, reason, daily=False)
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
    if re.search(r"\bwalk\w*\b.*\bworld\b|\bworld\b.*\bwalk\w*\b", goal, re.I):
        warnings.append("If you mean 40,000 km in one year, that is about 110 km a day. Is a shorter route realistic?")
    if re.search(r"\bTED\s+talk\b", goal, re.I) and not re.search(r"\bTEDx\b", goal, re.I):
        warnings.append("TED conference, independent TEDx event or another stage? "
                        "TED takes nominations. TEDx teams select locally. "
                        "A smaller conference can be a first audience.")
    if re.search(r"\bsteps?\b", goal, re.I):
        warnings.append("Count treadmill time, errands and regular breaks once before adding a walk.")
    return goal, warnings


def activate(db, key, reason, action, fallback, start, begins="", weekdays="daily", annual=""):
    with db:
        db.execute("BEGIN IMMEDIATE")
        assess(db, key, reason, action, fallback, start, begins, weekdays, annual)
        return save_plan(db, key, reason, action, fallback, start, begins, weekdays, annual)


def save_plan(db, key, reason, action, fallback, start, begins, weekdays, annual):
    # The caller holds a write transaction and has validated the pending goal.
    plan = db.execute("INSERT INTO plans(title,start) VALUES (?,?)", (action, start)).lastrowid
    db.execute("""UPDATE resolutions SET plan=?, reason=?, fallback=?, created=?
                  WHERE id=?""", (plan, reason, fallback, date.today().isoformat(), key))
    store_schedule(db, plan, normalize(start, begins, weekdays, annual))
    return plan


def reminder(db, plan, action, today):
    row = db.execute("SELECT fallback,created FROM resolutions WHERE plan=?", (plan,)).fetchone()
    if not row:
        return action
    fallback, created = row
    yesterday = (today - timedelta(days=1)).isoformat()
    outcome = db.execute("SELECT state FROM days WHERE plan=? AND day=?", (plan, yesterday)).fetchone()
    if created == today.isoformat():
        return f"{action} · Smaller option: {fallback}"
    if not outcome or outcome[0] not in MESSAGES:
        return action
    state = outcome[0]
    cutoff = (today - timedelta(days=30)).isoformat()
    used = dict(db.execute("SELECT message, last_used FROM message_history"))
    eligible = [line for line in MESSAGES[state] if used.get(line, "") <= cutoff]
    if not eligible:
        return action
    message = min(eligible, key=lambda line: used.get(line, ""))
    db.execute("INSERT OR REPLACE INTO message_history VALUES (?,?)", (message, today.isoformat()))
    if state == "skipped":
        return f"{action} · {message} Smaller option: {fallback}"
    return f"{action} · {message}"
