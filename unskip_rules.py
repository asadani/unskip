"""Local checks and message selection shared by the two setup interfaces."""
from datetime import date, datetime, timedelta
import re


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


def validate_action(*fields, daily=True):
    for field in fields:
        text = " ".join(field.casefold().split())
        if re.search(r"\b(?:harass|stalk|blackmail|poison|attack|hurt|kill) (?:myself|my |someone|people|them|him|her|a person|a coworker)", text):
            raise ValueError("This may harm someone. Choose a safe action before scheduling it.")
        if re.search(r"\b(?:go without sleep|stop eating entirely|starve myself)\b", text):
            raise ValueError("This could put you at risk. Choose a safer commitment.")
        if not daily:
            continue
        duration = re.search(r"\b(\d{1,6})\s*(hours?|hrs?|minutes?|mins?)\b", text)
        if duration:
            amount, unit = duration.groups()
            if int(amount) > (24 if unit.startswith("h") else 1440):
                raise ValueError("That daily action exceeds 24 hours. Choose a smaller step.")


def assess(db, key, reason, action, fallback, start):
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
    try:
        if datetime.strptime(start, "%H:%M").strftime("%H:%M") != start:
            raise ValueError
    except ValueError:
        raise ValueError("Use a local time from 00:00 to 23:59.") from None
    warnings = []
    conflicts = db.execute("SELECT COUNT(*) FROM plans WHERE start=?", (start,)).fetchone()[0]
    if conflicts:
        warnings.append(f"You already have {conflicts} commitment(s) at this time.")
    if re.search(r"\bwalk\w*\b.*\bworld\b|\bworld\b.*\bwalk\w*\b", goal, re.I):
        warnings.append("If you mean 40,000 km in one year, that is about 110 km a day. Is a shorter route realistic?")
    if not re.search(r"\d", action):
        warnings.append("How will you know when today's action is complete?")
    return goal, warnings


def activate(db, key, reason, action, fallback, start):
    with db:
        db.execute("BEGIN IMMEDIATE")
        assess(db, key, reason, action, fallback, start)
        plan = db.execute("INSERT INTO plans(title,start) VALUES (?,?)", (action, start)).lastrowid
        db.execute("""UPDATE resolutions SET plan=?, reason=?, fallback=?, created=?
                      WHERE id=?""", (plan, reason, fallback, date.today().isoformat(), key))
        return plan


MESSAGES = {
    "skipped": (
        "Pick up where you left off.",
        "What would make coming back easier today?",
        "A new day gives you another chance to start.",
    ),
    "partial": (
        "Yesterday's smaller step counts.",
        "You made time for the shorter version yesterday.",
        "Every small promise you keep gives you another reason to trust yourself.",
    ),
    "done": (
        "You logged this yesterday. Ready for today?",
        "What worked yesterday that you could repeat today?",
        "New Year's resolutions are made on exceptional days but must survive ordinary ones.",
    ),
}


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
