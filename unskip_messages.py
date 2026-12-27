"""Original prompts and excerpts from the project's supplied resolution notes."""

from unskip_proverbs import PROVERBS

MESSAGES = {
    "skipped": (
        "Pick up where you left off.",
        "What would make coming back easier today?",
        "A new day gives you another chance to start.",
        "Yesterday can stay in yesterday.",
        "You planned your year without knowing everything the year had planned for you.",
        "Would the short version fit this moment?",
        "You can begin again without catching up first.",
        "Has anything changed since you chose this time?",
        "A missed day leaves the next decision open.",
        "What can you clear out of the way before you begin?",
        "Give yourself the same latitude you would give a friend.",
        "How much time do you actually have right now?",
        "You chose a smaller step for days like this.",
        "What did yesterday teach you about the plan?",
        "A pause can help you see what needs adjusting.",
        "What would make the first minute easier?",
        "Today gets its own place on the calendar.",
        "Is there a quieter place to begin?",
        "The next step can be as small as you need.",
        "You can keep the goal and change the route.",
        "Would another time of day suit you better?",
        "There is no extra assignment for missing yesterday.",
        "Take a moment to remember why you chose this.",
        "Which part feels possible today?",
        "If circumstances have changed, the plan can change too.",
        "You already know more than you did on day one.",
        "Coming back is something you can practise.",
        "Is there something you could prepare now for later?",
        "What would you tell a friend who wanted to try again?",
        "Let today be an ordinary day, even if yesterday was difficult.",
    ),
    "partial": (
        "Yesterday's smaller step counts.",
        "You made time for the shorter version yesterday.",
        "Every small promise you keep gives you another reason to trust yourself.",
        "Which version fits today?",
        "You have a starting point you can repeat.",
        "Would yesterday's pace work again?",
        "The smaller version earned its place in the plan.",
        "How did it feel to make a little progress?",
        "You can decide how far to go once you begin.",
        "How much could you comfortably repeat this week?",
        "A small step can be a useful measure of your available time.",
        "What helped you get started yesterday?",
        "You have already tried a way to keep this manageable.",
        "A shorter session still deserves a place in the record.",
        "What did you learn about your limits yesterday?",
        "Keep the part of yesterday's approach that helped.",
        "You can stop after the small step if you need to.",
        "What could you simplify today?",
        "Does the smaller version deserve to become the usual one?",
        "Your plan has room for days of different sizes.",
        "An achievable promise can help rebuild confidence.",
        "How would you like to build on yesterday?",
        "The fallback worked once. Keep it handy.",
        "What was the most satisfying part of yesterday's effort?",
        "You have permission to repeat a small win.",
        "Could you make the first step even easier to reach?",
        "The little things you do still belong in the story of your year.",
        "What would be enough for today?",
        "Choose a pace that leaves room for the rest of your day.",
        "A little progress gives tomorrow a place to begin.",
    ),
    "done": (
        "You logged this yesterday. Ready for today?",
        "What worked yesterday that you could repeat today?",
        "New Year's resolutions are made on exceptional days but must survive ordinary ones.",
        "What helped you make time yesterday?",
        "Is there a part of this that you look forward to?",
        "Yesterday gives you a recent example to draw on.",
        "Keep today's promise the size you agreed to.",
        "What made starting feel easier last time?",
        "Did the timing work well for you yesterday?",
        "You can enjoy a win without immediately raising the target.",
        "Give yesterday's effort a moment of credit.",
        "What could you set up now to help tomorrow?",
        "Which part of the routine would you keep?",
        "One more ordinary day to practise.",
        "What are you beginning to notice about this habit?",
        "You kept a promise to yourself yesterday.",
        "Can you bring a little of yesterday's rhythm into today?",
        "Take a moment to enjoy what you're learning.",
        "What made this worth doing yesterday?",
        "A familiar starting point can save you a decision.",
        "Would doing this in the same place help?",
        "What would make the experience itself rewarding?",
        "Your last entry gives you something concrete to build on.",
        "Keep some energy for the next time.",
        "Did anything surprise you when you finished yesterday?",
        "What feels a little more familiar now?",
        "If the plan still fits, you can simply repeat it.",
        "Think back to the moment you decided to start yesterday.",
        "What would help this become part of an ordinary week?",
        "You have evidence that this fits at least one kind of day.",
    ),
}

REVIEW = {
    "motivation": "What could you still start on a low-energy day?",
    "expectations": "Given this week's pace, what deadline looks realistic?",
    "process": "Which action can you repeat on an ordinary day?",
    "overload": "Which commitment deserves your time first next week?",
    "all_or_nothing": "What would count as a small win on a difficult day?",
    "environment": "What could you put within reach before the next reminder?",
    "conviction": "Would you still choose this if nobody heard about it?",
    "reward": "What part of the activity itself did you enjoy?",
    "feedback": "Which change would you like to be able to see a month from now?",
    "recovery": "What would help you return after the next interruption?",
}


# One line per entry. Keep the text stable because it also keys the cooldown.
MESSAGES["returning"] = tuple("""You can come back without explaining where you've been.
Does this promise still fit the life you're living?
Start with what you remember. The rest can come back as you go.
A gap in the log tells only part of the story.
You may have made progress this log can't see.
The door back in can be smaller than the one you left through.
What has changed since you last checked in?
Take a moment to see whether the old plan still makes sense.
Would it feel good to try the familiar part first?
You get to choose how much of the old routine comes back.
If life got crowded, what has room to return?
A fresh attempt can borrow everything you learned before the pause.
Pick one piece you'd like to meet again.
You owe the calendar no explanation.
Would a gentler pace make it easier to return?""".splitlines())

MESSAGES["momentum"] = tuple("""What has become easier through repetition?
You have a routine worth learning from.
Which part feels almost automatic now?
Keep a little in reserve for the next round.
You can enjoy the pace you've found before you raise the bar.
What has helped you come back more than once?
You have a few examples now. Look for what they share.
The familiar part can carry you through a busy day.
How could you protect the conditions that helped you here?
What would you tell someone just starting out?
You know a way in. Use it again if it still fits.
Let a good rhythm stay simple.
Which small decision has paid off more than once?
Notice the distance between unfamiliar and ordinary.
Practice has given you something to fall back on.
Where are you spending less effort than you used to?
One advantage of practice is knowing how to begin.
What's the first sign that a session is going well?
When a routine works, you can leave it alone.
What have you stopped having to think about?
The next repetition can be just like the last.
What helps you finish with enough energy to return?
It's worth remembering how you got here.
How would you keep the best part on a day away from home?
You have more than a plan now. You have examples.
Which piece of this rhythm could travel with you?
Enjoy being someone who's tried this several times.
What keeps bringing you back to the work?
Would changing one small detail keep this interesting?
A familiar path leaves more attention for the view.
How much of this can you now do without a reminder?
Which part would you happily do twice?
You can build skill at the same pace for a while.
What has surprised you about sticking with this?
The routine has a history now. What would you like to keep?
What would help you hold this pace through a crowded week?
A repeatable effort has its own kind of ambition.
Which cue has earned a permanent place?
Look for one detail you notice now that you missed at first.
Where has practice made room for curiosity?
What has this rhythm given back to you?
Ordinary repetitions can be hard to appreciate from up close.
How could you celebrate without adding more work?
What have you learned about a comfortable stopping point?
Save some of the ease you've earned.""".splitlines())

MESSAGES["reflection"] = tuple("""You chose this before you knew how busy today would be. What still fits?
Which part of this would you do if nobody could see the result?
A calendar can hold more promises than a person can keep.
What would an ordinary Tuesday have to look like for this to work?
Look at the last time this went well. Who or what helped?
What would you have to say no to in order to say yes to this?
Notice what you reach for when a spare minute opens up.
Your surroundings cast a vote every time you walk into the room.
A promise made in public still needs a place in private.
What did you hope this would make room for?
If you had to drop the impressive part, what would you keep?
The easiest thing to measure can quietly become the whole goal.
Which part of this belongs to you, and which part belongs to someone else's expectations?
Would you still want the destination if this were the way there?
Try describing the work without mentioning the result.
What keeps taking the place you meant to give this?
The hour you keep borrowing from tomorrow already has plans.
A crowded week makes a good test of a small promise.
What gets easier in the rest of your life when you do this?
Who benefits from the time you're setting aside?
A goal can outlive the reason you chose it.
If the deadline vanished, would you pick this up today?
What would you keep doing after you hit the number?
The first reward might be how you feel ten minutes from now.
What part of this have you learned to enjoy?
It's possible to get better before the numbers move.
Whose timetable are you measuring yourself against?
A quiet improvement is easy to miss when you're watching the finish line.
When did this last feel like your choice?
What do you know now that you wish you'd known at the start?
A plan for your best day leaves the other days to chance.
What does the room invite you to do first?
A closed door can buy more focus than a new app.
Which decision could you make once instead of every morning?
What do you already do that gets you halfway there?
The cost of a new habit includes finding a home for the old one.
What has to happen just before this can begin?
Your routine starts a little earlier than the activity itself.
Which part of the setup takes longer than the work?
What could you put within reach before you leave?
The person who wrote the plan didn't have today's information.
What would change if you counted attempts for a while?
A goal with no room for interruptions depends on everyone else's cooperation.
If your friend had your week, what would you expect of them?
What does a good enough day look like from here?
How much of the difficulty comes from doing this alone?
Would company make this easier or more complicated?
Which obstacle is small enough to remove for good?
The best time on paper may be the busiest time at home.
What can you learn from the days when you forget all about it?
The finish line gets a photograph. The practice gets your evenings.
Which part would you miss if you stopped?
Your attention has a budget even when your calendar is empty.
How much effort goes into deciding whether to begin?
What would you do differently if you trusted slow progress?
A deadline can tell you when to finish. What tells you when to start?
What does this promise cost on a tired day?
If success arrived quietly, how would you recognize it?
What makes the next attempt worth having?
Some ambitions need a better question before they need more hours.
What are you willing to be a beginner at?
Which mistake taught you how to do the next part?
A choice that looks small today can change what feels normal next month.
What would you like to know by the end of this attempt?
The work you repeat becomes the work you know how to do.
What are you hoping confidence will let you try?
A first attempt gives doubt something specific to argue with.
What would make this interesting enough to come back to?
Your roughest attempt can answer a question your plan can't.
Which skill is hiding inside the goal?
What would you do if the outcome depended entirely on luck?
Choose a measure that can see the effort you control.
Where are you waiting for someone else's yes?
Would a different route still give you what you came for?
Which parts of two promises could share the same hour?
The same effort can serve two reasons.
What do you want to remember about this part of the year?
If you had one free afternoon, how much of it would you give this?
What would be worth protecting even in a busy season?
A change of plans can be an honest answer to a change of circumstances.
What did you assume would be easier by now?
Which expectation could you test this week?
How would you explain the point of this to someone you trust?
What would it take to make this feel less like an obligation?
What has this goal already taught you about your limits?
A routine can be useful long after it stops being exciting.
Where could a little play fit into the work?
What made you curious enough to begin?
What would a kinder measure of progress reveal?
The parts you find boring might be the parts worth simplifying.
What would you keep if you had to start over with half the time?
An honest estimate leaves room for the journey home.
What is the smallest change someone close to you might notice?
A day has edges. What will you leave outside them?
Which part of this promise still feels alive?
When you picture success, who else is in the picture?
What would make the effort worthwhile even if the result took twice as long?
The life you want has to fit inside a week you can actually live.
Which ordinary moment would you like to change?
A useful plan can answer one question on a hard day. What now?""".splitlines())

MESSAGES["action"] = tuple("""What could you finish before you check another tab?
Pick the first visible step and give it two minutes.
What exactly are you waiting to feel ready for?
Give the task a verb you could act on right now.
Your future self has been accepting deadlines you keep extending.
Which part have you been saving for a better mood?
Do one thing that will still be done tomorrow.
Before you improve the plan, try the first line of it.
What's the quickest way to make a real attempt?
Leave yourself something concrete to improve.
If you put this off again, when will the conditions actually change?
What would you begin if you had to stop in five minutes?
Try the part you can do without anyone replying.
Move one distraction out of arm's reach.
What could you do with the time it takes to negotiate with yourself?
Take the next step before you price another tool.
What would be on the other side of one awkward minute?
Give yourself permission to start in the middle.
Make one choice you've been keeping open.
What can you do before the next interruption?
The first draft of a habit is allowed to be clumsy.
Pick a stopping point small enough to see from here.
What's the first thing your hands need to do?
If the task feels huge, name the next thirty seconds.
Try a version too small to need a pep talk.
What would tomorrow have to offer that today can't?
Do the part you've already decided on.
How many times do you want to make this same decision?
What keeps winning the first five minutes?
If you're stuck choosing a method, try one round of the simplest.
Make the attempt before you grade it.
Go as far as the first real obstacle.
A little evidence beats another hour of guessing.
What's one question you can settle by trying?
Set a short timer and stop when you said you would.
Name the thing you're avoiding in plain words.
What would count as starting by the end of this break?
Do you need more information, or a first attempt?
Which bit are you hoping someone else will do?
Start with the easiest part that actually moves things forward.
What can you make easier before you sit down again?
Put the materials where the idea usually finds you.
Which part could happen while you're already up?
Try trading one scroll for one small attempt.
Before you add another goal, visit the one you already chose.
What would a useful ten minutes leave behind?
Pick one thing to finish badly enough to revise.
Take the first step while the reason is fresh.
Which delay is protecting your time, and which is spending it?
If you're saying later, give later a place to land.
One honest no can free up a useful yes.
Close the loop on one tiny piece of this.
What decision would get this moving again?
Could the next step be asking for help?
Write down where to pick up, then try that part.
What can you test with what you already own?
A clean slate is optional. Start with what's on the table.
Would you rather spend the next minute preparing or trying?
What's the smallest useful thing you can do offline?
Give the idea a trial run before you announce it.
Is there a real deadline hiding behind “someday”?
Choose what you'll leave unfinished on purpose.
Try one round without looking up how other people do it.
What would you start if nobody could interrupt for three minutes?
Make the next step specific enough to put on a sticky note.
Do the bit you'd be relieved to have behind you.
Which excuse disappears if you cut the task in half?
Spend one minute finding out whether it's as hard as you remember.
How small would this need to be to fit before your next meeting?
Take a turn at the work before you rearrange the list.
Try starting before you decide how long to stay.
Make a first move you can undo if you're wrong.
Is this waiting for a better time or a clearer decision?
The next available minute has arrived.
What will be different when you close this window?""".splitlines())

MESSAGES["humour"] = tuple("""Tomorrow has declined your meeting invitation.
Your to-do list has requested a smaller font.
A wild free minute appeared. Quick, before it evolves into a meeting.
Your side quest would like a turn as the main quest.
The snooze button is getting suspiciously good at its job.
Past you left a ticket. The acceptance criteria are negotiable.
The backlog is starting to qualify as an archive.
Today's forecast calls for scattered opportunities with a chance of snacks.
Your comfort zone has excellent Wi-Fi.
Procrastination has enabled automatic renewal.
The perfect moment is still stuck in customs.
Future you is currently out of office.
Your tabs have formed a small, independent nation.
One tiny commit before the next context switch?
Your ambition and your calendar should probably meet.
The planning committee has had plenty of biscuits. Shall we begin?
Somewhere a perfectly good notebook is waiting for its second page.
Your excuse has passed all its unit tests.
Loading motivation… feel free to start without it.
The task has been sitting so long it's asking for a standing desk.
You've got enough open loops to knit a scarf.
Is this a blocker or a very persuasive loading screen?
The couch has submitted a compelling counteroffer.
A small step has fewer dependencies.
Your New Year's enthusiasm left no forwarding address.
The ideal time is running late again.
Your reminder would like to keep this meeting under a minute.
Today's tiny task is available in travel size.
The calendar is full. Has anyone checked the pockets?
This is your regularly scheduled interruption of the interruptions.
Your goal is still on the free trial of “eventually”.
The first pancake has volunteered to be imperfect.
Have you tried turning the plan off and going outside?
Even the progress bar had to start at one pixel.
Your excuses have excellent uptime.
Five minutes. That's barely enough time to choose a podcast.
The grand opening can be a very small opening.
Your future self would like fewer surprise assignments.
If thinking about it counted, we'd need a bigger scoreboard.
One small step for you, one giant inconvenience for procrastination.
The task is locally available. No download required.
A change of scenery might be as close as the next chair.
The best productivity app might be the close button.
Your mouse has travelled miles. How about a change of driver?
The road to someday has a suspicious number of roundabouts.
Your idea would like to leave the group chat.
A tiny win fits in the overhead compartment.
One fewer thing for tonight's ceiling to ask you about.
The timer is ready for its extremely short career.
That little checkbox has been practising its smile.""".splitlines())

MESSAGES["calendar"] = tuple("""January changes the calendar. It doesn't change the conditions that made December difficult.
What would you like to bring with you from last year?
Let the first week teach you what the rest of January needs.
January has room for a second beginning.
Try a pace you'd still welcome in February.
Which part of your New Year's optimism can you turn into a routine?
What could survive the first busy week of the year?
Start the year with a promise small enough to keep on a weekday.
What would you like to know about yourself by the end of January?
The year is young enough to experiment.
What has the first half of the year taught you about your time?
Halfway through the calendar, which promise still earns its place?
What would you change if you were planning the second half from scratch?
Keep one lesson from the last six months close at hand.
Midyear is a good time to retire an assumption.
What could you simplify for the second half of the year?
Which part of January's plan would you choose again in July?
Half a year leaves plenty of ordinary days to try again.
What surprised you most about the first six months?
A midyear adjustment can be a sign you've been paying attention.
What would feel good to carry into next year?
December is a good month to notice quiet progress.
Which part of this year deserves a thank-you?
What could you finish gently before the calendar turns?
Which goal can you let go of with a clear conscience?
What would you like next January to inherit?
Leave room in December for the life around the goal.
What did this year make possible that you hadn't planned?
One promise worth keeping can cross the year with you.
What would you tell the person who made this year's list?
A new month is a useful excuse to check your assumptions.
What belongs on this month's shorter list?
Which part of last month would you like to repeat?
What can you make easier before this month fills up?
Give one familiar habit a better spot in the new month.
How much space does this month really have?
Which promise will get first choice of your time this month?
What would you like to have tried by month's end?
What did last month's schedule teach you?
Choose one thing this month can do without.
What part of this week would you like to repeat?
A fresh week can start with a familiar step.
What will be the busiest day of this week?
Which day this week has room for the longer version?
What could you prepare before the week gets crowded?
Give this week's most important promise a place to land.
What's already on the calendar that could help this week?
What would make this week a little easier to finish?
Pick one useful experiment for the next seven days.
What is one thing future you could thank you for by Sunday?""".splitlines())

MESSAGES["proverb"] = tuple(
    f"“{line}” — English proverb (Preston #{entry})" for entry, line in PROVERBS.items()
)


def calendar_lines(today):
    lines = MESSAGES["calendar"]
    if today.month == 1:
        return lines[:10]
    if today.month == 7 or (today.month == 6 and today.day >= 24):
        return lines[10:20]
    if today.month == 12:
        return lines[20:30]
    if today.day <= 3:
        return lines[30:40]
    if today.weekday() == 0:
        return lines[40:]
    return ()
