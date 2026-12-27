"""Local prototype for private reminders at agent turn boundaries."""

import argparse
from contextlib import closing
from datetime import datetime
import os
from pathlib import Path
import sqlite3
import time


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
        CREATE TABLE IF NOT EXISTS last_signal (
            id INTEGER PRIMARY KEY, stamp INTEGER NOT NULL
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
        return row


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="Create a daily reminder")
    add.add_argument("--at", required=True, metavar="HH:MM")
    commands.add_parser("status", help="Show today's plan")
    done = commands.add_parser("done", help="Log today's completion")
    done.add_argument("id", type=int)
    viewer = commands.add_parser("watch", help="Show reminders in this terminal")
    viewer.add_argument("--scheduled", action="store_true",
                        help="Check the clock independently of coding sessions")
    args = parser.parse_args()
    folder = data_dir()
    with closing(connect(folder)) as db, db:
        today = datetime.now().date().isoformat()
        if args.command == "add":
            try:
                start = datetime.strptime(args.at, "%H:%M").strftime("%H:%M")
            except ValueError:
                parser.error("Use a local time from 00:00 to 23:59")
            title = input("Daily commitment: ").strip()
            if not title or not title.isprintable():
                parser.error("Enter a printable commitment")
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
        elif args.command == "done":
            if not db.execute("SELECT 1 FROM plans WHERE id=?", (args.id,)).fetchone():
                parser.error("Unknown commitment")
            db.execute("INSERT OR REPLACE INTO days VALUES (?, ?, 'done')", (args.id, today))
            print(f"Recorded #{args.id} for {today}.")
        elif args.command == "watch":
            print("Watching for scheduled times." if args.scheduled else "Waiting for a turn to end.", flush=True)
            try:
                watch(db, folder, args.scheduled)
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
