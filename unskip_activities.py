"""Optional per-activity targets within one plan and one reminder schedule."""
from datetime import date
from unicodedata import normalize

from unskip_safety import screen
from unskip_schedule import planning_year

SCHEMA = """
    CREATE TABLE IF NOT EXISTS activities (
        plan INTEGER, name TEXT, target INTEGER NOT NULL,
        PRIMARY KEY (plan, name)
    );
    CREATE TABLE IF NOT EXISTS activity_days (
        plan INTEGER, day TEXT, name TEXT, state TEXT NOT NULL,
        PRIMARY KEY (plan, day, name)
    );
"""


def canonical(name):
    return normalize("NFKC", " ".join(name.split())).casefold()


def parse(spec):
    targets = {}
    seen = set()
    for pair in spec.split(","):
        name, _, count = pair.partition("=")
        name, count = name.strip(), count.strip()
        if (not name or not name.isprintable() or name.startswith("-") or len(name) > 80
                or not count.isdecimal() or len(count) > 3 or not 1 <= int(count) <= 366):
            raise ValueError("Use Activity=annual target (1–366), separated by commas.")
        screen(name)
        if canonical(name) in seen:
            raise ValueError("Give each activity a distinct name.")
        seen.add(canonical(name))
        targets[name] = int(count)
    screen(" ".join(targets))
    return targets


def prepare(spec, begins, annual):
    if not spec:
        return {}, begins, annual
    targets = parse(spec)
    if annual and str(sum(targets.values())) != annual:
        raise ValueError("Leave annual blank or match the sum of the activity targets.")
    return targets, begins or f"{planning_year(date.today())}-01-01", ""


def read(db, plan):
    return dict(db.execute("SELECT name,target FROM activities WHERE plan=? ORDER BY rowid", (plan,)))


def label(targets):
    return " · ".join(f"{name} {target}/year" for name, target in targets.items())


def attach(db, plan, targets):
    if not targets:
        return
    row = db.execute("""SELECT annual FROM plans p JOIN schedules s ON s.plan=p.id
                        WHERE p.id=?""", (plan,)).fetchone()
    if row is None:
        raise ValueError("Choose a saved resolution with a schedule.")
    existing = read(db, plan)
    if existing and existing.keys() != targets.keys():
        raise ValueError("Keep existing activity names to preserve their history.")
    if row[0] and row[0] != sum(targets.values()):
        raise ValueError("Activity targets must add up to the current annual target.")
    db.executemany("INSERT OR REPLACE INTO activities VALUES (?,?,?)",
                   [(plan, name, target) for name, target in targets.items()])
    db.execute("UPDATE schedules SET annual=NULL WHERE plan=?", (plan,))


def record(db, plan, day, names, state):
    targets = read(db, plan)
    lookup = {canonical(name): name for name in targets}
    if not targets and names:
        raise ValueError("Set up activities for this plan first.")
    if targets and (not names or any(canonical(n) not in lookup for n in names)):
        raise ValueError("Choose one or more activities: " + ", ".join(targets))
    selected = list(dict.fromkeys(lookup[canonical(n)] for n in names))
    if selected:
        legacy = db.execute("""SELECT 1 FROM days WHERE plan=? AND day=?
            AND state IN ('done','skipped','partial')
            AND NOT EXISTS (SELECT 1 FROM activity_days WHERE plan=? AND day=?)""",
                            (plan, day, plan, day)).fetchone()
        if legacy:
            raise ValueError("This date already has an unassigned entry. Its history was kept.")
        db.executemany("INSERT OR REPLACE INTO activity_days VALUES (?,?,?,?)",
                       [(plan, day, name, state) for name in selected])
        # The existing reminder logic uses one daily summary. Reviews count each activity.
        states = {r[0] for r in db.execute(
            "SELECT state FROM activity_days WHERE plan=? AND day=?", (plan, day))}
        state = next(s for s in ("done", "partial", "skipped", "unrecorded") if s in states)
    db.execute("INSERT OR REPLACE INTO days VALUES (?, ?, ?)", (plan, day, state))
    return ", ".join(selected)


def status(db, plan, today, targets):
    states = dict(db.execute("SELECT name,state FROM activity_days WHERE plan=? AND day=?", (plan, today)))
    return " · ".join(f"{name} {target}/year ({states.get(name, 'unrecorded')})"
                      for name, target in targets.items())


def review(db, plan, targets, begins, today, since):
    end = today.isoformat()
    first = max(begins, f"{today.year}-01-01")
    week = max(begins, since)
    counts = dict(db.execute("""SELECT name,COUNT(*) FROM activity_days
        WHERE plan=? AND day BETWEEN ? AND ? AND state='done' GROUP BY name""", (plan, first, end)))
    totals = dict(db.execute("""SELECT state,COUNT(*) FROM activity_days
        WHERE plan=? AND day BETWEEN ? AND ? GROUP BY state""", (plan, week, end)))
    legacy = db.execute("""SELECT COUNT(*) FROM days d WHERE plan=? AND day BETWEEN ? AND ?
        AND state='done' AND NOT EXISTS (SELECT 1 FROM activity_days a
        WHERE a.plan=d.plan AND a.day=d.day)""", (plan, first, end)).fetchone()[0]
    breakdown = " · ".join(f"{name} {counts.get(name, 0)}/{target}" for name, target in targets.items())
    credit = sum(min(counts.get(name, 0), target) for name, target in targets.items())
    print(f"  {today.year} · {breakdown}")
    print(f"  {sum(counts.values())} sessions · {credit}/{sum(targets.values())} toward annual targets")
    if legacy:
        print(f"  Earlier completed days kept separately (activity unknown): {legacy}")
    return tuple(totals.get(state, 0) for state in ("done", "partial", "skipped"))
