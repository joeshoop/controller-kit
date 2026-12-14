# controller-kit

A motivated Controller for Claude Code + [Paseo](https://paseo.sh): one long-lived session that keeps your work moving toward *shipped*, while every issue gets its own clean session, worktree and branch.

It's a set of plain files: two skills, one ranking rule, a prompt or two, a git safety hook and a ~50-line Paseo plugin. Run `/controller-setup` from this folder and it asks you a few questions and installs your version.

## The loop

```
          morning plan (heartbeat, weekdays)
                    │
                    ▼
   ┌──────────── Controller ◄───────────────────────────┐
   │   ranks by up-next.md, offers ONE easy yes          │
   │   "next: ABC-123 <title>, due Thu. Start it?"       │
   │                    │ yes                            │
   │                    ▼                                │
   │   resume ABC-123 → new worktree + session,          │
   │                    seeded with the last handoff     │
   │                    │                                │
   │                    ▼                                │
   │   issue session does the work, opens the PR         │
   │                    │                                │
   │                    ▼                                │
   │   park → push, **Parked** handoff on the issue,     │
   │          remove the worktree, archive the session   │
   │                    │                                │
   │                    ▼                                │
   └── controller-notify: "Ended ABC-123 (archived)" ────┘
```

## Why it works (the rules worth stealing)

- **The issue is the unit of work.** One issue = one branch = one PR = one worktree = one session. Sessions are scratch; anything worth keeping is on the branch or in a `**Parked**` comment on the issue. So you can close any session any time, and `/resume` rebuilds it cold.
- **The Controller holds no state.** It reconciles: branches, PRs, sessions and tracker status should agree, and where they don't, it fixes the obvious ones and asks about the rest. What it must remember (deferrals, who you're waiting on) lives in `up-next.md`, not the chat, because chats get compacted.
- **Ship first.** Before offering anything new, it checks your open PRs and offers the shipping move that's ready: merge, update from main, ask for review, or ship-or-close anything older than a week. Unfinished work is the expensive kind.
- **One easy yes.** Every offer is one line ending in a question you can answer from your phone. You approve every spawn, merge and outgoing message; it drafts, never sends.
- **A small slot limit** (default 2 issue sessions) keeps it from starting more than you can finish. Quick questions ("asides") don't count.
- **Plan first, extra labeled as extra.** Planned and due work outranks whatever's shiny.
- **It knows when to stop.** After hours it stops offering new work, nudges you to wrap up once, and tags anything you start anyway with how far past the day it is.
- **Terse relays.** When a session reports back, the Controller relays one line ("ABC-123 is waiting on you: mapping approach"). Details stay in that session.
- **A state line on every reply:** "Still running: X (since 14:27)" or "Nothing running; waiting on you for Y". You always know whether to wait.
- **Guards block real loss, not command shapes.** `guard-git.py` stops git commands that would destroy uncommitted or unpushed work, by checking the repo's state rather than pattern-matching. Sessions are told never to route around it.

## What's in here

| Path | What |
|---|---|
| `controller/controller.prompt.md` | First prompt for the Controller session |
| `controller/up-next.md` | The ranking and offer rules: the one file you tune |
| `controller/morning-plan.prompt.md` | Weekday morning heartbeat |
| `skills/resume/` | Open an issue in a fresh worktree + session, seeded with its handoff |
| `skills/park/` | Save, hand off, tear down; plus `idle-sweep.py`, which, after hours only, nudges sessions idle an hour to park themselves |
| `skills/controller-setup/` | The installer interview |
| `claude-md/issue-rule.md` | The tracker + git rules every session follows (goes in `~/.claude/CLAUDE.md`) |
| `hooks/guard-git.py` | PreToolUse hook that blocks destructive git when it would lose work |
| `paseo-plugin/controller-notify/` | Tells the Controller when an issue session closes or is archived |
| `launchd/` | Optional idle-sweep job for macOS |

## Requirements

Claude Code, Paseo (≥ 0.13, plugins enabled), `gh`, and an issue-tracker MCP. The skills are written against Linear's MCP; for another tracker, map `get_issue`, `list_comments`, `save_comment`, `save_issue` and `list_issues`. The idle sweep is macOS launchd; use cron or a systemd timer elsewhere.

## Tuning it

Talk to the Controller. "Don't offer X before Monday", "rank due dates higher", "after 6pm only offer personal stuff": ask it to put the rule in `up-next.md`. That file is the whole personality; keep it short.
