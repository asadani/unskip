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

from unskip_rules import (
    activate, assess, check_text, reminder, review_question, save_goals, save_plan, validate_action,
)


def data_dir():
    override = os.environ.get("UNSKIP_HOME")
    return Path(override).expanduser() if override else Path.home() / ".unskip"


def connect(folder):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(folder / "plans.sqlite")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS plans (
            id INTEGER PRIMARY KEY, title TEXT NOT NULL, start TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS days (
            plan INTEGER, day TEXT, state TEXT NOT NULL,
            PRIMARY KEY (plan, day)
        );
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
    return db


def claim(db, now, signal_stamp=None):
    """Claim one eligible reminder across all viewers for this local day."""
    day = now.date().isoformat()
    with db:
        db.execute("BEGIN IMMEDIATE")
        if signal_stamp is not None:
            result = db.execute("""
                INSERT INTO last_signal VALUES (1, ?)
                ON CONFLICT(id) DO UPDATE SET stamp = excluded.stamp
                WHERE excluded.stamp > last_signal.stamp
            """, (signal_stamp,))
            if not result.rowcount:
                return None
        row = db.execute("""
            SELECT id, title FROM plans
            WHERE start <= ? AND NOT EXISTS (
                SELECT 1 FROM days WHERE plan = plans.id AND day = ?
            )
            ORDER BY start, id LIMIT 1
        """, (now.strftime("%H:%M"), day)).fetchone()
        if row:
            db.execute("INSERT INTO days VALUES (?, ?, 'shown')", (row[0], day))
            return row[0], reminder(db, row[0], row[1], now.date())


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


def onboard(db):
    print("What are your resolutions? Enter one per line, then a blank line.")
    goals = []
    while goal := ask("> ", optional=True):
        goals.append(goal)
    save_goals(db, goals)
    pending = dict(db.execute("SELECT id, goal FROM resolutions WHERE plan IS NULL ORDER BY id"))
    if not pending:
        print("No pending resolutions.")
        return
    for key, goal in pending.items():
        print(f"[{key}] {goal}")
    choice = ask("Which one matters most this week? Enter its number or leave blank to save: ", True)
    if not choice:
        return
    if choice not in {str(key) for key in pending}:
        print("Unknown number. List saved. Run init again to choose.")
        return
    key = int(choice)
    reason = ask("What makes this important to you? (optional) ", True)
    print("Think about last week's schedule. What would have fitted on a busy day?")
    action = ask("Daily action to show in your reminder: ")
    fallback = ask("Smaller alternative for difficult days: ")
    while True:
        try:
            start = datetime.strptime(ask("Local time (HH:MM): "), "%H:%M").strftime("%H:%M")
            break
        except ValueError:
            print("Use a time from 00:00 to 23:59.")
    print(f"\nGoal: {pending[key]}")
    if reason:
        print(f"Why: {reason}")
    print(f"Every day from {start}: {action}\nSmaller option: {fallback}")
    _, warnings = assess(db, key, reason, action, fallback, start)
    for warning in warnings:
        print(warning)
    if ask("Is this realistic and safe for you and others? Activate [y/N] ", True).lower() not in ("yes", "y"):
        print("Goal saved for later. The proposed schedule was discarded.")
        return
    plan = activate(db, key, reason, action, fallback, start)
    print(f"Activated daily commitment #{plan}.")


def review(db, today, plan_id=None):
    print(f"Week ending {today} · recorded activity")
    since = (today - timedelta(days=6)).isoformat()
    rows = db.execute("""
        SELECT p.id, p.title, r.goal, r.fallback, r.created,
               COUNT(CASE WHEN d.state='done' THEN 1 END),
               COUNT(CASE WHEN d.state='partial' THEN 1 END),
               COUNT(CASE WHEN d.state='skipped' THEN 1 END)
        FROM plans p LEFT JOIN resolutions r ON p.id=r.plan
        LEFT JOIN days d ON p.id=d.plan AND d.day BETWEEN ? AND ?
        WHERE (? IS NULL OR p.id=?)
        GROUP BY p.id ORDER BY p.id
    """, (since, today.isoformat(), plan_id, plan_id)).fetchall()
    if not rows:
        print("No matching plans.")
        return
    for key, title, goal, fallback, created, full, partial, skipped in rows:
        print(f"[{key}] {goal or title}")
        if created:
            print(f"  Since {created} · {title} · Smaller option: {fallback}")
        print(f"  Last 7 days: {full} completed, {partial} partial, {skipped} skipped")
        if created:
            question = review_question(today, full, partial, skipped, len(rows))
            if question:
                print(f"  {question}")
    print("Unlogged days are unknown.")


def handle_hook(folder):
    """Emit a user-facing Stop notice. Every failure must let the turn finish."""
    try:
        event = json.load(sys.stdin)
        if not isinstance(event, dict) or event.get("hook_event_name") != "Stop":
            return
        if event.get("agent_id") or event.get("stop_hook_active"):
            return
        path = folder / "plans.sqlite"
        if not path.is_file():
            return
        with closing(sqlite3.connect(path, timeout=0.15)) as db:
            row = claim(db, datetime.now())
        if row:
            print(json.dumps({"systemMessage": f"Unskip [{row[0]}] {row[1]}"}))
    except (OSError, ValueError, sqlite3.Error, RecursionError):
        return


def conversation_plan(db, confirmed):
    """Preview without saving, then activate only a confirmed plan."""
    plan = json.load(sys.stdin)
    fields = ("goal", "reason", "action", "fallback", "start")
    if not isinstance(plan, dict) or set(plan) != set(fields):
        raise ValueError("Expected goal, reason, action, fallback and start.")
    if not all(isinstance(value, str) for value in plan.values()):
        raise ValueError("Use text for every plan field.")
    goal, reason, action, fallback, start = [plan[key].strip() for key in fields]
    check_text(goal)
    data = (reason, action, fallback, start)
    with db:
        db.execute("BEGIN IMMEDIATE")
        existing = db.execute("""
            SELECT p.id FROM resolutions r JOIN plans p ON p.id=r.plan
            WHERE r.goal=? AND r.reason=? AND p.title=? AND r.fallback=? AND p.start=?
        """, (goal, *data)).fetchone()
        if existing:
            print(f"Already active as #{existing[0]}.")
            return
        pending = db.execute("SELECT id FROM resolutions WHERE goal=? AND plan IS NULL", (goal,)).fetchone()
        key = pending[0] if pending else db.execute(
            "INSERT INTO resolutions(goal) VALUES (?)", (goal,)).lastrowid
        _, warnings = assess(db, key, *data)
        if confirmed:
            number = save_plan(db, key, *data)
            print(f"Activated daily commitment #{number}.")
        else:
            db.rollback()
            print(json.dumps({"goal": goal, "reason": reason, "action": action,
                              "fallback": fallback, "start": start, "checks": warnings}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("hook", help="Handle an agent Stop event from stdin")
    plan = commands.add_parser("plan", help="Preview an agent-supplied JSON plan from stdin")
    plan.add_argument("--confirm", action="store_true", help="Save a reviewed plan")
    web = commands.add_parser("web", help="Open local browser onboarding")
    web.add_argument("--no-open", action="store_true")
    commands.add_parser("init", help="Save a resolution list and confirm one daily plan")
    report = commands.add_parser("review", help="Review the last seven days")
    report.add_argument("id", nargs="?", type=int, help="Limit the report to this plan")
    add = commands.add_parser("add", help="Create a daily reminder")
    add.add_argument("--at", required=True, metavar="HH:MM")
    commands.add_parser("status", help="Show today's plan")
    outcomes = {"done": "done", "partial": "partial", "skip": "skipped", "undo": "unrecorded"}
    for command in outcomes:
        entry = commands.add_parser(command, help=f"Set a day's outcome to {outcomes[command]}")
        entry.add_argument("id", type=int)
        entry.add_argument("--date", type=date.fromisoformat, default=date.today())
    viewer = commands.add_parser("watch", help="Show reminders in this terminal")
    viewer.add_argument("--scheduled", action="store_true",
                        help="Check the clock independently of coding sessions")
    args = parser.parse_args()
    folder = data_dir()
    if args.command == "hook":
        handle_hook(folder)
        return
    with closing(connect(folder)) as db, db:
        today = datetime.now().date().isoformat()
        if args.command == "plan":
            try:
                conversation_plan(db, args.confirm)
            except ValueError as error:
                parser.error(str(error))
        elif args.command == "web":
            from unskip_web import serve
            serve(lambda: connect(folder), open_browser=not args.no_open)
        elif args.command == "init":
            try:
                onboard(db)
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
                SELECT id, start, title, COALESCE(state, 'unrecorded')
                FROM plans LEFT JOIN days ON plan = id AND day = ?
                ORDER BY start, id
            """, (today,)).fetchall()
            print(f"{today} · {len(rows)} daily commitments")
            for key, start, title, state in rows:
                print(f"[{key}] {start}  {title}  ({state})")
        elif args.command in outcomes:
            row = db.execute("""SELECT created FROM plans p LEFT JOIN resolutions r
                                ON p.id=r.plan WHERE p.id=?""", (args.id,)).fetchone()
            if not row:
                parser.error("Unknown commitment")
            day = args.date.isoformat()
            if day > today or (row[0] and day < row[0]):
                parser.error("Choose a date within the active plan, up to today.")
            state = outcomes[args.command]
            db.execute("INSERT OR REPLACE INTO days VALUES (?, ?, ?)", (args.id, day, state))
            print(f"Recorded #{args.id} for {day}: {state}.")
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
