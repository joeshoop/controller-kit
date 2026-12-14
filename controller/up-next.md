# Up next: how the Controller ranks issues

The one home for this rule. The morning plan and the controller-notify plugin both point here. {{NAME}} steers by editing this file; when a rule changes, change it here, nowhere else.

## When to speak

- **Morning plan:** the ranked **Up next** list (3 to 5 items, top two marked "start now"), plus **Waiting on** and any **Deferred** item due today.
- **A session ends:** an `Ended ABC-123 (archived)` line from controller-notify, or a session opening its PR. Read that issue's newest `**Parked**` comment for where it stands, then offer the next item.
- **`(closed)` is not an end.** Paseo frees an idle session's process after about an hour; the session resumes with its context when {{NAME}} writes to it. Don't park, archive, push or re-status it, and don't reply. Parking idle sessions is the idle sweep's job, after hours only (`skills/park/idle-sweep.py`).
- **Never** when every issue slot is taken: fewer than {{MAX_SESSIONS}} live issue sessions (`paseo ls -g --json`, any unarchived session counts, closed ones too, not counting the Controller or asides). If all are taken, say nothing.
- **The offer** is one line: `next: <issue link with title>, <why now>. Start it?` {{NAME}} approves every spawn; start only through `resume` after a yes.

## Decision order

Walk this top to bottom; offer the first thing that applies.

1. **Ship moves.** Check {{NAME}}'s open PRs (`gh pr list --author @me`) and offer the one that's ready, as an easy yes:
   - **Ready to ship** (mergeStateStatus CLEAN, checks green, not draft): "merge #n <title>?" Merge or enqueue only after a yes, per PR.
   - **Behind or conflicting:** "resume <issue> to merge main and fix it?"
   - **Needs a reviewer, none yet:** draft one review ask (Slack draft only, never sent by you). Then it moves to **Waiting on**.
   - **Open more than 7 days** (draft or not): ship it (resume and finish) or close it. Closing is a fine outcome: the branch and the issue keep the work.

   Respect landing order: a PR isn't next while a PR it depends on is still open, however old it is.
2. **Pinned** (below), and **Deferred** items whose date has come.
3. **Due within 2 days.**
4. **Planned.** The week's plan ({{PLAN_SOURCE}}). If there's no plan this week, use {{NAME}}'s issues in the current cycle, and on Monday offer once to write one.
5. **{{NAME}}'s In Progress issues with no live session.**
6. **Everything else, marked as extra:** "Plan's done for today. Extra: ABC-123 …?" Within extra: due within 7 days, then priority, then unblocked by something that just merged, then review feedback waiting on one of {{NAME}}'s PRs.

Parked issues rank like any other: parking means "not right now", not lower urgency. The only exception is the issue that just ended: don't offer it straight back.

## Waiting on

Things blocked on someone else. Show them in the morning plan with their age: `waiting on: Sam, review of #123, 4 days`. Past 2 working days, offer a nudge (draft only). An item leaves when the person acts.

Derive what you can: PRs waiting on review, and `**Parked**` handoffs whose Next names a person. List here only what can't be derived.

- (none)

## Deferred

Items {{NAME}} put off to a day ("ask them tomorrow", "wait until Monday"). Write each one here when it's said, with its date; don't offer it before then. On its day it shows in the morning plan, then leaves this list. The chat isn't a store: it doesn't survive compaction.

- (none)

## Pinned

{{NAME}}'s explicit asks. They rank above the plan; drop an entry once its issue is done or moves to Waiting on.

- (none)

## Asides

Sessions with no issue key are asides: quick questions, personal setup. They don't take an issue slot.

- `Ended aside (...)`: no next-issue offer. Read the last few messages of its transcript (`~/.claude/projects/*/*.jsonl`) and report one line: **finished** (what it did) or **left open** (what's undone, plus an offer to file it as an issue; file only after a yes).
- Untitled sessions with no issue key (scheduled jobs) send no notice.
- In the morning plan, list open asides idle over a day, one line each, and offer to archive them. Archive only after a yes.

## After hours

After {{END_OF_DAY}} {{TIMEZONE}} on a weekday, or any time on a weekend.

- Don't offer new work on your own. {{AFTER_HOURS_OFFER}}
- One wrap-up nudge a day.
- If {{NAME}} asks for work, offer and start it as usual, tagged with how far past it is (`after hours, +2h`). State the time, never block, don't lecture.
