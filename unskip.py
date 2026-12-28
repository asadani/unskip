"""Local prototype for private reminders at agent turn boundaries."""

import argparse
import sys
import json
from contextlib import closing
from datetime import date, datetime, timedelta
import os
from pathlib import Path
import sqlite3
import time

import unskip_activities as activities
from unskip_display import MODES, turn_tip, working_line
from unskip_safety import allowed, screen
from unskip_schedule import SCHEMA, WEEK, banner, describe, normalize, planning_year, store_schedule
from unskip_rules import (
    activate, assess, check_text, pick_message, reminder, review_question, save_goals, save_plan, validate_action,
)


def data_dir():
    override = os.environ.get("UNSKIP_HOME")
    return Path(override).expanduser() if override else Path.home() / ".unskip"


def connect(folder, timeout=5):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(folder / "plans.sqlite", timeout=timeout)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS plans (
            id INTEGER PRIMARY KEY, title TEXT NOT NULL, start TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS days (
            plan INTEGER, day TEXT, state TEXT NOT NULL,
            PRIMARY KEY (plan, day)
        );
        CREATE TABLE IF NOT EXISTS deferred_alerts (plan INTEGER PRIMARY KEY, day TEXT);
        CREATE TABLE IF NOT EXISTS message_history (
            message TEXT PRIMARY KEY, last_used TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS last_signal (
            id INTEGER PRIMARY KEY, stamp INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS resolutions (
            id INTEGER PRIMARY KEY, goal TEXT NOT NULL, plan INTEGER UNIQUE,
            reason TEXT, fallback TEXT, created TEXT
        );
    """)
    db.execute(SCHEMA)
    db.executescript(activities.SCHEMA)
    return db


def claim(db, now, signal_stamp=None, *, viewer=None):
    """Claim one eligible reminder across all viewers for this local day."""
    day = now.date().isoformat()
    with db:
        db.execute("BEGIN IMMEDIATE")
        if viewer:
            # Status commands are polled repeatedly. Keep the notice visible in
            # the claiming session only, until logged or the display interval ends.
            db.execute("""CREATE TABLE IF NOT EXISTS status_notice (
                session TEXT PRIMARY KEY, plan INTEGER, expires REAL, message TEXT
            )""")
            db.execute("DELETE FROM status_notice WHERE expires<=?", (now.timestamp(),))
            current = db.execute("""
                SELECT n.plan, n.message FROM status_notice n
                JOIN days d ON d.plan=n.plan AND d.day=? AND d.state='shown'
                WHERE n.session=?
            """, (day, viewer)).fetchone()
            if current:
                return current
        if signal_stamp is not None:
            result = db.execute("""
                INSERT INTO last_signal VALUES (1, ?)
                ON CONFLICT(id) DO UPDATE SET stamp = excluded.stamp
                WHERE excluded.stamp > last_signal.stamp
            """, (signal_stamp,))
            if not result.rowcount:
                return None
        rows = db.execute("""
            SELECT plans.id, title, r.goal, r.reason, r.fallback FROM plans
            LEFT JOIN schedules s ON s.plan=plans.id
            LEFT JOIN resolutions r ON r.plan=plans.id
            WHERE start != '' AND start <= ?
            AND (s.begins IS NULL OR s.begins <= ?)
            AND NOT EXISTS (SELECT 1 FROM deferred_alerts WHERE plan=plans.id AND day=?)
            AND (s.weekdays IS NULL OR s.weekdays='daily' OR instr(s.weekdays, ?) > 0)
            AND NOT EXISTS (
                SELECT 1 FROM days WHERE plan = plans.id AND day = ?
            )
            ORDER BY start, plans.id
        """, (now.strftime("%H:%M"), day, day, WEEK[now.weekday()], day))
        for key, title, goal, reason, fallback in rows:
            if not allowed(title, goal or "", reason or "", fallback or ""):
                continue
            db.execute("INSERT INTO days VALUES (?, ?, 'shown')", (key, day))
            text = reminder(db, key, title, now.date())
            if viewer:
                db.execute("INSERT OR REPLACE INTO status_notice VALUES (?,?,?,?)",
                           (viewer, key, now.timestamp() + 120, text))
            return key, text


def watch(db, folder, scheduled):
    signal = folder / "turn-ended"
    previous = time.time_ns()
    while True:
        now = time.time_ns()
        try:
            stamp = signal.stat().st_mtime_ns
        except FileNotFoundError:
            stamp = 0
        fresh = stamp > previous and 0 <= now - stamp < 60_000_000_000
        previous = max(previous, stamp)
        if scheduled or fresh:
            row = claim(db, datetime.now(), None if scheduled else stamp)
            if row:
                print(f"[{row[0]}] {row[1]}", flush=True)
        time.sleep(30 if scheduled else 1)


def ask(prompt, optional=False):
    while True:
        value = input(prompt).strip()
        if value.isprintable() and (value or optional):
            return value
        print("Use plain text on one line.")


def onboard(db, spec=""):
    targets = activities.parse(spec) if spec else {}
    year = planning_year(date.today())
    if sys.stdout.isatty() and "NO_COLOR" not in os.environ and os.environ.get("TERM") != "dumb":
        print(f"\033[36m{banner(year)}\033[0m")
    print(f"✨ What would you like to do in {year}?")
    print("Type, paste or dictate your resolutions. One per line, then a blank line.")
    goals = []
    while goal := ask("> ", optional=True):
        goals.append(goal)
    if save_goals(db, goals):
        print("Some entries need a safe, clearer description and were left out.")
    pending = dict(db.execute("SELECT id, goal FROM resolutions WHERE plan IS NULL ORDER BY id"))
    if not pending:
        print("No pending resolutions.")
        return
    for key, goal in pending.items():
        print(f"[{key}] {goal}")
    choice = ask("Which one would you like to set up? Enter its number or leave blank to save: ", True)
    if not choice:
        return
    if choice not in {str(key) for key in pending}:
        print("Unknown number. List saved. Run init again to choose.")
        return
    key = int(choice)
    reason = ask("Why? (optional) ", True)
    action = ask("What will you do? ")
    fallback = ask("Smaller option (optional): ", True) or "Resume when it fits."
    first = date(year, 1, 1)
    default = first.isoformat() if targets or date.today().month in (1, 12) else "today"
    entry = ask(f"Reminder [HH:MM mon,wed] or blank to track only. Start {default}, "
                "or type from today / from YYYY-MM-DD: ", True)
    timing, _, begins = entry.partition("from ")
    begins = begins.strip() or default
    if begins.lower() == "today":
        begins = date.today().isoformat()
    parts = timing.split()
    start = parts[0] if parts else ""
    weekdays = parts[1] if len(parts) > 1 else "daily"
    if len(parts) > 2:
        raise ValueError("Use HH:MM and optional comma-separated weekdays.")
    schedule = normalize(start, begins, weekdays)
    print(f"\nGoal: {pending[key]}")
    if reason:
        print(f"Why: {reason}")
    print(f"{describe(start, *schedule)} · {action}\nSmaller option: {fallback}")
    if targets:
        print(activities.label(targets))
    _, warnings = assess(db, key, reason, action, fallback, start, begins, weekdays)
    for warning in warnings:
        print(warning)
    if ask("Is this realistic and safe for you and others? Activate [y/N] ", True).lower() not in ("yes", "y"):
        print("Goal saved for later. The proposed schedule was discarded.")
        return
    plan = activate(db, key, reason, action, fallback, start, begins, weekdays, targets=targets)
    print(f"Saved commitment #{plan}.")


def review(db, today, plan_id=None):
    print(f"Week ending {today} · recorded activity")
    since = (today - timedelta(days=6)).isoformat()
    rows = db.execute("""
        SELECT p.id, p.title, r.goal, r.fallback, r.created, r.reason,
               COUNT(CASE WHEN d.state='done' THEN 1 END),
               COUNT(CASE WHEN d.state='partial' THEN 1 END),
               COUNT(CASE WHEN d.state='skipped' THEN 1 END)
        FROM plans p LEFT JOIN resolutions r ON p.id=r.plan
        LEFT JOIN schedules s ON s.plan=p.id
        LEFT JOIN days d ON p.id=d.plan AND d.day BETWEEN ? AND ?
            AND d.day >= COALESCE(s.begins, r.created, '')
        WHERE (? IS NULL OR p.id=?)
        GROUP BY p.id ORDER BY p.id
    """, (since, today.isoformat(), plan_id, plan_id)).fetchall()
    if not rows:
        print("No matching plans.")
        return
    for key, title, goal, fallback, created, reason, full, partial, skipped in rows:
        if not allowed(title, goal or "", reason or "", fallback or ""):
            print(f"[{key}] Plan needs safety review. Reminders suppressed.")
            continue
        print(f"[{key}] {goal or title}")
        schedule = db.execute("""SELECT start, begins, weekdays, annual FROM plans
                                LEFT JOIN schedules ON plan=id WHERE id=?""", (key,)).fetchone()
        targets = activities.read(db, key)
        print(f"  {describe(*schedule)}")
        begins = schedule[1] or created or ""
        if begins > today.isoformat():
            if targets:
                print("  " + activities.label(targets))
            print("  Upcoming · tracking hasn't started yet.")
            continue
        if targets:
            full, partial, skipped = activities.review(db, key, targets, begins, today, since)
        elif schedule[3]:
            year = today.year
            logged = db.execute("""SELECT COUNT(*) FROM days WHERE plan=? AND state='done'
                                   AND day BETWEEN ? AND ?""",
                                (key, max(begins, f"{year}-01-01"), today.isoformat())).fetchone()[0]
            print(f"  {year} · {logged}/{schedule[3]} completed days")
        if created:
            print(f"  Since {begins} · {title} · Smaller option: {fallback}")
        window = f"From {begins}" if begins > since else "Last 7 days"
        if targets:
            window += " · sessions"
        print(f"  {window}: {full} completed, {partial} partial, {skipped} skipped")
        if created:
            question = review_question(today, full, partial, skipped, len(rows))
            if question:
                print(f"  {question}")
    print("Unlogged days are unknown.")


def handle_hook(folder, mode="reminders-only"):
    """Emit a user-facing Stop notice. Every failure must let the turn finish."""
    try:
        event = json.load(sys.stdin)
        if not isinstance(event, dict) or event.get("hook_event_name") != "Stop":
            return
        if event.get("agent_id") or event.get("stop_hook_active"):
            return
        path = folder / "plans.sqlite"
        if not path.is_file() and mode == "reminders-only":
            return
        now = datetime.now()
        with closing(connect(folder, timeout=0.15)) as db:
            row = claim(db, now)
            message = f"Unskip [{row[0]}] {row[1]}" if row else turn_tip(db, now, mode)
        if message:
            print(json.dumps({"systemMessage": message}))
    except (OSError, ValueError, sqlite3.Error, RecursionError):
        return


def statusline(folder, mode):
    """Antigravity CLI displays stdout separately from the model conversation."""
    try:
        event = json.load(sys.stdin)
        if not isinstance(event, dict):
            return
        now = datetime.now()
        state = event.get("agent_state")
        if state in ("working", "tool_use"):
            line = working_line(now, mode)
            if line:
                print(line)
            return
        session = event.get("conversation_id") or event.get("session_id")
        if state != "idle" or not isinstance(session, str) or not session:
            return
        path = folder / "plans.sqlite"
        if not path.is_file():
            return
        with closing(sqlite3.connect(path, timeout=0.15)) as db:
            db.execute(SCHEMA)
            row = claim(db, now, viewer=session)
        if row:
            print(f"Unskip [{row[0]}] {row[1]}")
    except (OSError, ValueError, sqlite3.Error, RecursionError):
        return


def conversation_plan(db, confirmed):
    """Preview without saving, then activate only a confirmed plan."""
    plan = json.load(sys.stdin)
    fields = ("goal", "reason", "action", "fallback", "start", "begins", "weekdays", "annual")
    if not isinstance(plan, dict) or set(plan).difference((*fields, "activities")):
        raise ValueError("Expected a resolution with an action and optional timing.")
    if not all(isinstance(value, str) for value in plan.values()):
        raise ValueError("Use text for every plan field.")
    goal, reason, action, fallback, start, begins, weekdays, annual = (
        plan.get(name, "").strip() for name in fields
    )
    targets, begins, annual = activities.prepare(plan.get("activities", "").strip(), begins, annual)
    check_text(goal)
    screen(goal, reason, action, fallback, *targets)
    fallback = fallback or "Resume when it fits."
    schedule = normalize(start, begins, weekdays, annual)
    data = (reason, action, fallback, start, begins, weekdays, annual)
    with db:
        db.execute("BEGIN IMMEDIATE")
        existing = db.execute("""
            SELECT p.id FROM resolutions r JOIN plans p ON p.id=r.plan
            WHERE r.goal=? AND r.reason=? AND p.title=? AND r.fallback=? AND p.start=?
        """, (goal, *data[:4])).fetchone()
        if existing:
            if targets and activities.read(db, existing[0]) != targets:
                raise ValueError(f"Plan #{existing[0]} already exists. Use activities to set its targets.")
            print(f"Already saved as #{existing[0]}. Use schedule to change reminders.")
            return
        pending = db.execute("SELECT id FROM resolutions WHERE goal=? AND plan IS NULL", (goal,)).fetchone()
        key = pending[0] if pending else db.execute(
            "INSERT INTO resolutions(goal) VALUES (?)", (goal,)).lastrowid
        _, warnings = assess(db, key, *data)
        if confirmed:
            number = save_plan(db, key, *data)
            activities.attach(db, number, targets)
            details = f" · {activities.label(targets)}" if targets else ""
            print(f"Saved commitment #{number}. {describe(start, *schedule)}{details}")
        else:
            db.rollback()
            print(json.dumps({"goal": goal, "reason": reason, "action": action,
                              "fallback": fallback, "schedule": describe(start, *schedule), "checks": warnings, "activities": targets}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    quote = commands.add_parser("quote", help="Show one local quote or prompt")
    quote.add_argument("style", nargs="?", default="proverb",
                       choices=("proverb", "reflection", "action", "humour", "calendar"))
    commands.add_parser("welcome", help="Show this planning year and opening question")
    group = commands.add_parser("activities", help="Set independent annual activity targets")
    group.add_argument("id", type=int)
    group.add_argument("targets", help="Comma-separated activity=target pairs")
    timing = commands.add_parser("schedule", help="Change reminders without losing history")
    timing.add_argument("id", type=int)
    mode = timing.add_mutually_exclusive_group(required=True)
    mode.add_argument("--at", metavar="HH:MM")
    mode.add_argument("--quiet", action="store_true", help="Track without reminders")
    timing.add_argument("--days", help="daily or mon,wed,fri")
    timing.add_argument("--from", dest="begins")
    timing.add_argument("--annual", help="Target completed days per calendar year")
    hook = commands.add_parser("hook", help="Handle an agent Stop event from stdin")
    hook.add_argument("--mode", choices=MODES, default="reminders-only")
    line = commands.add_parser("statusline", help="Render the Antigravity CLI status line")
    line.add_argument("--mode", choices=MODES, default="subtle")
    plan = commands.add_parser("plan", help="Preview an agent-supplied JSON plan from stdin")
    plan.add_argument("--confirm", action="store_true", help="Save a reviewed plan")
    web = commands.add_parser("web", help="Open local browser onboarding")
    web.add_argument("--no-open", action="store_true")
    init = commands.add_parser("init", help="Save a resolution list and confirm one plan")
    init.add_argument("--activities", default="", help="Comma-separated activity=target pairs")
    report = commands.add_parser("review", help="Review the last seven days")
    report.add_argument("id", nargs="?", type=int, help="Limit the report to this plan")
    add = commands.add_parser("add", help="Create a daily reminder")
    add.add_argument("--at", required=True, metavar="HH:MM")
    commands.add_parser("status", help="Show today's plan")
    outcomes = {"done": "done", "partial": "partial", "skip": "skipped", "undo": "unrecorded"}
    for command in outcomes:
        entry = commands.add_parser(command, help=f"Set a day's outcome to {outcomes[command]}")
        entry.add_argument("id", type=int)
        entry.add_argument("activities", nargs="*", help="Activity names for a combined plan")
        entry.add_argument("--date", type=date.fromisoformat, default=date.today())
    viewer = commands.add_parser("watch", help="Show reminders in this terminal")
    viewer.add_argument("--scheduled", action="store_true",
                        help="Check the clock independently of coding sessions")
    args = parser.parse_args()
    if args.command == "welcome":
        today = date.today()
        print(f"✨ Unskip · {planning_year(today)}   (local date {today})")
        return
    folder = data_dir()
    if args.command == "hook":
        handle_hook(folder, args.mode)
        return
    if args.command == "statusline":
        statusline(folder, args.mode)
        return
    with closing(connect(folder)) as db, db:
        today = datetime.now().date().isoformat()
        if args.command == "quote":
            db.execute("BEGIN IMMEDIATE")
            print(pick_message(db, date.fromisoformat(today), [args.style])
                  or "No fresh line in that category today.")
        elif args.command == "activities":
            db.execute("BEGIN IMMEDIATE")
            try:
                targets = activities.parse(args.targets)
                activities.attach(db, args.id, targets)
            except ValueError as error:
                parser.error(str(error))
            print(f"[{args.id}] {activities.label(targets)}")
        elif args.command == "schedule":
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT annual,begins,weekdays FROM plans LEFT JOIN schedules ON plan=id WHERE id=?",
                             (args.id,)).fetchone()
            if row is None:
                parser.error("Unknown commitment")
            if args.annual is not None and activities.read(db, args.id):
                parser.error("Use activities to change the individual annual targets.")
            annual = args.annual if args.annual is not None else str(row[0] or "")
            start = args.at or ""
            try:
                if start:
                    fields = db.execute("""
                        SELECT p.title, r.goal, r.reason, r.fallback FROM plans p
                        LEFT JOIN resolutions r ON p.id=r.plan WHERE p.id=?
                    """, (args.id,)).fetchone()
                    screen(*(field or "" for field in fields))
                schedule = normalize(start, args.begins or row[1] or "", args.days or row[2] or "daily", annual)
            except ValueError as error:
                parser.error(str(error))
            db.execute("UPDATE plans SET start=? WHERE id=?", (start, args.id))
            store_schedule(db, args.id, schedule)
            print(f"[{args.id}] {describe(start, *schedule)}")
        elif args.command == "plan":
            try:
                conversation_plan(db, args.confirm)
            except ValueError as error:
                parser.error(str(error))
        elif args.command == "web":
            from unskip_web import serve
            serve(lambda: connect(folder), open_browser=not args.no_open)
        elif args.command == "init":
            try:
                onboard(db, args.activities)
            except ValueError as error:
                parser.error(str(error))
        elif args.command == "review":
            review(db, date.today(), args.id)
        elif args.command == "add":
            try:
                start = datetime.strptime(args.at, "%H:%M").strftime("%H:%M")
            except ValueError:
                parser.error("Use a local time from 00:00 to 23:59")
            title = input("Daily commitment: ").strip()
            if not title or not title.isprintable():
                parser.error("Enter a printable commitment")
            try:
                validate_action(title)
            except ValueError as error:
                parser.error(str(error))
            result = db.execute("INSERT INTO plans(title,start) VALUES (?,?)", (title, start))
            print(f"Added #{result.lastrowid} for {start} daily.")
        elif args.command == "status":
            rows = db.execute("""
                SELECT id, start, title, COALESCE(state, 'unrecorded'), begins, weekdays, annual
                FROM plans LEFT JOIN days d ON d.plan = id AND day = ? LEFT JOIN schedules s ON s.plan=id
                ORDER BY start, id
            """, (today,)).fetchall()
            print(f"{today} · {len(rows)} commitments")
            for key, start, title, state, begins, weekdays, annual in rows:
                targets = activities.read(db, key)
                if begins and begins > today:
                    state = "upcoming"
                    if targets:
                        state += " · " + activities.label(targets)
                elif targets:
                    state = activities.status(db, key, today, targets)
                print(f"[{key}] {describe(start, begins, weekdays, annual)}  {title}  ({state})")
        elif args.command in outcomes:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("""SELECT COALESCE(s.begins,r.created), title, goal, reason, fallback
                                FROM plans p LEFT JOIN resolutions r ON p.id=r.plan
                                LEFT JOIN schedules s ON p.id=s.plan WHERE p.id=?""", (args.id,)).fetchone()
            if not row:
                parser.error("Unknown commitment")
            if args.command in ("done", "partial") and not allowed(*(field or "" for field in row[1:])):
                parser.error("This plan needs a safety review.")
            day = args.date.isoformat()
            if row[0] and day < row[0]:
                parser.error(f"Tracking starts on {row[0]}. No entry saved.")
            if day > today:
                parser.error("Choose a date within the active plan, up to today.")
            state = outcomes[args.command]
            try:
                selected = activities.record(db, args.id, day, args.activities, state)
            except ValueError as error:
                parser.error(str(error))
            suffix = f" · {selected}" if selected else ""
            print(f"Recorded #{args.id} for {day}: {state}{suffix}.")
        elif args.command == "watch":
            print("Watching for scheduled times." if args.scheduled else "Waiting for a turn to end.", flush=True)
            try:
                watch(db, folder, args.scheduled)
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\nStopped.")
