"""Static copy for client UI. No personal data or task input is used here."""


MODES = ("subtle", "immersive", "reminders-only")
SPINNERS = [
    "Negotiating with tomorrow",
    "Debugging the snooze button",
    "Compiling good intentions",
    "Looking for January you",
    "Refactoring excuses",
    "Checking the human backlog",
    "Rebasing on reality",
    "Untangling good intentions",
    "Optimising the tea break",
    "Pinging future you",
    "Caching a little courage",
    "Turning someday into today",
    "Counting open tabs",
    "Making room for real life",
    "Rebooting the weekend",
    "Rescuing a spare minute",
    "Rounding up loose ends",
    "Unmuting ambition",
    "Reviewing the plot twist",
    "Finding a gap in the calendar",
    "Chasing a runaway deadline",
    "Consulting the kettle",
    "Scheduling spontaneity",
    "Putting the pro in progress",
    "Hunting for a missing bookmark",
    "Taking the scenic route",
    "Saving a seat for tomorrow",
    "Loading a second wind",
    "Dusting off the bucket list",
    "Merging plans with reality",
    "Giving the keyboard a break",
    "Running a reality check",
    "Reclaiming five minutes",
    "Returning from someday",
    "Tickling the task list",
    "Persuading the progress bar",
]
TIPS = [
    "What did you hope to do with the time automation saved you?",
    "A five-minute plan can fit where a perfect afternoon never will.",
    "What would you start if you could stop after one minute?",
    "The compiler can wait for you, too.",
    "You planned your year without knowing everything the year had planned for you.",
    "Which promise would you keep even if nobody knew?",
    "An empty square on the calendar is allowed to stay empty.",
    "What would make tomorrow's first step easier?",
    "That idea you keep thinking about deserves a line in a notebook.",
    "Some things on your to-do list might belong on a calendar.",
    "What can you finish before the next cup of tea?",
    "You can change the plan and keep the promise.",
    "A small beginning leaves you somewhere to return to.",
    "Which two things on your list could share a first step?",
    "A reminder is an invitation. You decide whether now works.",
    "The next ten minutes are still yours.",
    "Is there a smaller version you would actually enjoy?",
    "A new tab is a curious place to look for more time.",
    "Where would this goal have fitted into last week?",
    "Your side project remembers where you left off.",
    "What's one thing you can take off today's list?",
    "The easiest way back might be the part you liked best.",
    "A blank page only needs one imperfect sentence.",
    "When the build finishes, what would you like to have started?",
]


def turn_tip(db, now, mode):
    """Rate-limit optional Codex notices across concurrent sessions."""
    if mode == "reminders-only":
        return None
    day = now.date().isoformat()
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS tip_rotation (
            id INTEGER PRIMARY KEY, day TEXT, shown REAL, position INTEGER, count INTEGER
        )""")
        previous = db.execute("SELECT day, shown, position, count FROM tip_rotation WHERE id=1").fetchone()
        position, count = 0, 0
        if previous:
            last_day, shown, position, count = previous
            if day != last_day:
                count = 0
            if count >= (1 if mode == "subtle" else 3) or now.timestamp() - shown < 7200:
                return None
        db.execute("INSERT OR REPLACE INTO tip_rotation VALUES (1,?,?,?,?)",
                   (day, now.timestamp(), position + 1, count + 1))
        return "Unskip · " + TIPS[position % len(TIPS)]


def working_line(now, mode):
    if mode == "reminders-only":
        return ""
    slot = int(now.timestamp()) // 30
    if mode == "subtle":
        return "Unskip · " + SPINNERS[slot % len(SPINNERS)] + "…"
    if slot % 2:
        return "Unskip · " + TIPS[(slot // 2) % len(TIPS)]
    return "Unskip · " + SPINNERS[(slot // 2) % len(SPINNERS)] + "…"
