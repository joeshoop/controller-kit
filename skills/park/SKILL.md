---
name: park
description: >
  Use when {{NAME}} says "park this", "save state and close", "wrap this up", "I'm done for today", "let's stop
  here", "close this session", "cycle this session", "switch to something else", or invokes /park [ABC-123].
  Also offer it (don't run it unasked) when a session working on a branch is clearly winding down. Saves the current worktree's work to its branch, writes a handoff comment
  on the Linear issue, stops dev servers, and removes the worktree and Paseo workspace, so the work can
  be picked up later in a clean session with /resume. Not for merged work: clean those up with your normal worktree cleanup.
---

# Park

The goal: after parking, nothing lives only in this session. The code is on the remote branch, and the context is in a Linear comment that `/resume` reads back.

Run it from inside the session being parked, because that session knows what's done and what's next.

## 1. Find the work

- Worktree: the current one (`git rev-parse --show-toplevel`). If it's the root clone (`{{REPO}}`) or the branch is `main`, stop and ask. Parking never commits to main or removes the root clone.
- Issue: parked work always ends up on an issue. Look in this order:
  1. the argument, or a issue-key id in the branch name;
  2. an issue this session already named or commented on (scroll back);
  3. the branch's PR, if any: its title or body often names the issue (`gh pr list --head <branch> --state all`);
  4. Linear search (`list_issues query=<branch name>`, then a query on the work's topic), keeping only {{NAME}}'s open issues that clearly match.

  One clear match: use it. Several: ask (unattended: pick none, and file a new one that links the candidates). None: **file one** in {{DEFAULT_TEAM}}, assigned to {{NAME}}, status Todo, titled for the work, with the branch, the PR if any and the worktree path in the description. Tell {{NAME}} it's new.
- State: `~/.claude/skills/park/worktree-state.sh <worktree>`. It prints the branch, dirty and unpushed counts, untracked files, and processes whose cwd is in the worktree.

## 2. Save the code

- With uncommitted changes, show {{NAME}} the untracked list first if it holds anything that looks like a secret or scratch output (`.env*`, credentials, large binaries, `tmp/`). Leave those out. Otherwise:
  ```
  git add -A && git commit -m "WIP: parked <YYYY-MM-DD> [skip ci]" -m "<one line on where it stands>" -m "Co-Authored-By: ..."
  ```
  Parking is a checkpoint {{NAME}} asked for, so a WIP commit is fine here.
- Push following the Git Workflow rule in `~/.claude/CLAUDE.md` (fetch, fast-forward from the remote branch, merge `origin/main` if behind), then `git push -u origin <branch>`. One exception: a WIP park doesn't merge `origin/main`, since that can bring conflicts into half-finished work; `/resume` does it at pickup instead.
- Rerun the state script: `dirty=0` and `unpushed=0` are required before step 4. Untracked files left out on purpose are reported, not lost silently.

## 3. Write the handoff

Post one comment on the issue (`save_comment`). It must start with the `**Parked**` marker, because `/resume` finds the newest comment that does:

```
**Parked <YYYY-MM-DD>** · branch `<branch>` · <PR link, or "no PR">

**Where it stands:** <1–3 sentences>

**Next:**
- <the first concrete step>
- …

**Open questions:** <for {{NAME}} or others, or "none">

+++ Agent notes

<files in play, commands that verify it (tests, the Storybook story, the preview URL), decisions made and why, dead ends to avoid>

+++
```

Write it for a fresh session with no memory of this one. The Agent notes carry the detail; the top stays short.

Status: move the issue from **In Progress** to **Todo**, so In Progress means "has a live worktree". Leave review states (Ready for Review, Reviewed, In Review) and anything else unchanged.

## 4. Tear down

Show {{NAME}} a one-line summary (branch pushed, comment link, what will be stopped and removed) and wait for their go-ahead before this step; removal is the part that's hard to undo.

These steps are the whole safety check; parked work isn't finished, so an open PR is expected and doesn't block removal.

1. **Nothing would be lost**, checked right before removal: `git -C <wt> status --porcelain` is empty, and `git -C <wt> branch -r --list 'origin/*' --contains $(git -C <wt> rev-parse HEAD)` names at least one branch. Record that HEAD as the checked commit. Never use `--force`.
2. **Stop the dev servers** the state script listed (`next dev`, Storybook, vite, e2e servers; nothing else): `kill <pid>`, then `kill -9` any still alive after a few seconds. The script already leaves out this session's own process tree.
3. Remove `tailscale serve` entries that pointed at those servers' ports (`tailscale serve status`).
4. **Remove the worktree and the local branch** (the remote branch stays; that's where the work lives now):
   - Paseo-owned (path under `~/.paseo/worktrees/`): find its workspace with `list_workspaces` (match `cwd`). Archiving removes the worktree and ends this session, so it's the very last call.
   - Otherwise: `git -C {{REPO}} worktree remove <wt>`, then archive any Paseo workspace attached to it.
5. Local branch deletion: check `git -C {{REPO}} worktree list --porcelain` has no other `branch refs/heads/<branch>`, then `git update-ref -d 'refs/heads/<branch>' <checked commit>`. That fails if the branch moved, which is the point. For a Paseo-owned worktree the branch is still checked out until the archive, so skip this and delete it on the next `/resume` or cleanup instead.
6. Anything else the worktree created outside itself (test databases, containers): stop it, or say what's left.

Before archiving, reply with what was saved: branch, commit, comment link, and `/resume ABC-123` as the way back.

Don't message the Controller: the controller-notify Paseo plugin tells it when this session is archived, and it reads the handoff comment from Linear.

## Unattended

`idle-sweep.py` (launchd, every 30 minutes) sends an "Auto-park" prompt to a Paseo session idle an hour or more in a worktree on a branch, but only after hours (weekdays from 15:00, and weekends). During the work day it parks nothing, so sessions keep their context. {{NAME}} isn't there to answer, so the same steps run with these changes:

- **No go-ahead wait** before step 4. The safety checks are the gate instead.
- **No issue is not a blocker:** follow step 1's lookup and file a new issue when nothing clearly matches, labelled in the description as filed by auto-park.
- **Anything that would need a question stops teardown**, but saving and the handoff still happen as far as they can:
  - untracked files that look like secrets or scratch: leave them out and keep the worktree;
  - the pull can't fast-forward, the push is rejected, or a safety check in step 4 fails: keep the worktree.
- In the handoff comment, write `**Parked** (auto, idle)` so it's clear {{NAME}} didn't call it.
- When teardown is skipped, end with one line saying why ("Auto-park kept the worktree: untracked `notes.md` needs a look"). The sweep won't nudge this session again for 24 hours.

To keep a session from ever being auto-parked, give its Paseo agent the label `park=never`.
