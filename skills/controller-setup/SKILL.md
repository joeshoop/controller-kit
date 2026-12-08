---
name: controller-setup
description: >
  Use when someone runs /controller-setup or asks to "install the controller kit", "set up the Controller".
  Interviews the user, fills the kit's {{PLACEHOLDERS}}, and installs the Controller's files, skills,
  hook and Paseo plugin. Shows every file before writing it into ~/.claude.
---

# Controller setup

Run from a clone of controller-kit. The goal is the user's own setup, not a copy of someone else's: ask, then fill.

## 1. Check prerequisites

Each missing one gets one line on how to get it; don't install anything without a yes.

- Claude Code, and Paseo with its CLI on PATH (`paseo --version`).
- `gh` signed in (`gh auth status`).
- An issue tracker MCP. The skills are written for Linear (`get_issue`, `list_comments`, `save_comment`, `save_issue`, `list_issues`). For another tracker, map those five calls and say so in the files.
- macOS for the launchd idle sweep (optional; skip on Linux or use a systemd timer / cron).

## 2. Ask

One question at a time, with a suggested default:

| Placeholder | Question | Default |
|---|---|---|
| `{{NAME}}` | What should sessions call you? | first name |
| `{{REPO}}`, `{{REPO_NAME}}` | Path of the main repo clone | — |
| `{{TRACKER}}`, `{{TRACKER_ISSUE_URL}}` | Tracker, and an issue URL prefix | Linear, `https://linear.app/<workspace>/issue/` |
| `{{ISSUE_PREFIXES}}` | Team keys, as a regex alternation | e.g. `ENG\|OPS` |
| `{{DEFAULT_TEAM}}` | Team for issues park files when none matches | the first key's team |
| `{{REVIEW_STATE}}`, `{{DONE_STATE}}` | Status names for "PR open" and "merged" | In Review, Done |
| `{{SESSION_PROVIDER}}` | Paseo provider/model for issue sessions | `claude/<current model>` |
| `{{MAX_SESSIONS}}` | How many issue sessions at once | 2 |
| `{{PLAN_SOURCE}}` | Where the week's plan lives | current tracker cycle |
| `{{END_OF_DAY}}`, `{{TIMEZONE}}` | When the workday ends | 17:00, system timezone |
| `{{AFTER_HOURS_OFFER}}` | What to offer after hours | "Offer nothing; one wrap-up nudge." |
| `{{BRIEFING_STEP}}` | Anything to show first in the morning plan (calendar, an assistant's briefing file)? | "Show today's calendar if a calendar MCP is connected; otherwise skip." |
| `{{HOME}}` | — | `$HOME` |

## 3. Fill and install

Replace every placeholder (then `grep -rn '{{' .` must be empty), and show each file's diff before writing it.

- `skills/resume`, `skills/park` → `~/.claude/skills/`
- `controller/up-next.md` → `~/.claude/controller/up-next.md`
- `claude-md/issue-rule.md` → append to `~/.claude/CLAUDE.md` (show the user where; don't duplicate an existing git section)
- `hooks/guard-git.py` → `~/.claude/hooks/`, and add to `~/.claude/settings.json`:
  `"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "python3 ~/.claude/hooks/guard-git.py"}]}]}` (merge with existing hooks).
- `paseo-plugin/controller-notify` → `~/.claude/controller/controller-notify`, `npm install`, `npm run typecheck`, set `"pluginsEnabled": true` in `~/.paseo/config.json`, then install it with Paseo's plugin commands (`paseo plugin --help`) and `paseo plugin reload`.
- Optional: `launchd/com.example.paseo-idle-park.plist` → `~/Library/LaunchAgents/` (rename the label), `launchctl load` it.

## 4. Start the Controller

- Create a Paseo agent titled exactly `Controller` (the plugin finds it by that name) with the label `park=never`, and `controller/controller.prompt.md` as its first prompt.
- In that session, create the morning heartbeat from `controller/morning-plan.prompt.md`.
- Smoke test: start a throwaway issue with `resume`, `park` it, and check the Controller gets `Ended ABC-123 (archived)` and offers a next item.
