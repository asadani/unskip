"""Local calendar rules. An empty time means tracking without reminders."""
from datetime import date, datetime


WEEK = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
SCHEMA = """
    CREATE TABLE IF NOT EXISTS schedules (
        plan INTEGER PRIMARY KEY, begins TEXT NOT NULL,
        weekdays TEXT NOT NULL, annual INTEGER
    )
"""


def planning_year(today):
    return today.year + int(today.month == 12)


def normalize(start, begins="", weekdays="daily", annual="", *, now=None):
    now = now or datetime.now()
    if start:
        try:
            if datetime.strptime(start, "%H:%M").strftime("%H:%M") != start:
                raise ValueError
        except ValueError:
            raise ValueError("Use HH:MM or leave the time blank for no reminders.") from None
    try:
        first = date.fromisoformat(begins) if begins else now.date()
    except ValueError:
        raise ValueError("Use YYYY-MM-DD for the first day.") from None
    if annual and not begins:
        first = date(planning_year(now), 1, 1)
    weekdays = weekdays.lower().replace(" ", "") or "daily"
    if weekdays != "daily":
        selected = set(weekdays.split(","))
        if not selected.issubset(WEEK):
            raise ValueError("Use daily or comma-separated days such as mon,wed,fri.")
        weekdays = ",".join(day for day in WEEK if day in selected)
    if annual and (not annual.isdecimal() or len(annual) > 3 or not 1 <= int(annual) <= 366):
        raise ValueError("Annual target must be 1–366 completed days.")
    return first.isoformat(), weekdays, int(annual) if annual else None


def describe(start, begins, weekdays, annual):
    parts = [f"{weekdays or 'daily'} from {start}" if start else "Track only"]
    if begins:
        parts.append(f"starting {begins}")
    if annual:
        parts.append(f"{annual} days/year")
    return " · ".join(parts)


def store_schedule(db, key, schedule):
    db.execute("INSERT OR REPLACE INTO schedules VALUES (?,?,?,?)", (key, *schedule))
    now = datetime.now()
    clock = db.execute("SELECT start FROM plans WHERE id=?", (key,)).fetchone()[0]
    # A cached status line must disappear when the user changes this schedule.
    db.execute("DELETE FROM status_notice WHERE plan=?", (key,))
    db.execute("DELETE FROM deferred_alerts WHERE plan=?", (key,))
    if clock and clock <= now.strftime("%H:%M"):
        db.execute("INSERT INTO deferred_alerts VALUES (?,?)", (key, now.date().isoformat()))


def banner(year):
    digits = ("75557", "26227", "71747", "71717", "55711",
              "74717", "74757", "71111", "75757", "75717")
    rows = []
    for row in range(5):
        cells = []
        for digit in str(year):
            bits = int(digits[int(digit)][row])
            cells.append("".join("██" if bits & bit else "  " for bit in (4, 2, 1)))
        rows.append("  ".join(cells).rstrip())
    return "\n".join(rows)
