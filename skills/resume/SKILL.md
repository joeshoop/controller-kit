---
name: resume
description: >
  Use when {{NAME}} says "start ABC-123", "let's work on ABC-123", "pick up / resume / continue ABC-123",
  "get back to <issue topic>", or invokes /resume ABC-123; also when they raise a different issue mid-session
  (offer to open it in its own session instead of drifting). Opens a clean Paseo session in its own worktree on the issue's
  branch, seeded with the issue and its last /park handoff. Works for new issues too: with no branch yet,
  it branches off origin/main using Linear's branch name.
---

# Resume

The counterpart of `/park`. Run it from any session (a home or planning session is fine). It doesn't do the work; it sets up a new session that does.

## 1. Read the issue

- `get_issue <id>`: title, status, `gitBranchName`, attachments (PRs and branches).
- `list_comments <id>`: the newest comment that starts with `**Parked**` is the handoff. There may be none (new work, or parked before this skill existed); then the issue description and the latest comments are the context.

## 2. Pick the branch

In this order:
1. The branch named in the handoff.
2. The head branch of an open PR on the issue (`gh pr view <n> --json headRefName`).
3. A remote branch containing the issue id: `git ls-remote --heads origin | grep -i <abc-123>`. If several match, ask.
4. Otherwise none exists yet: new branch `gitBranchName` off `origin/main`.

Then check `git -C {{REPO}} worktree list`. If the branch is already checked out somewhere, don't make a second worktree. Tell {{NAME}} where it is and whether a session is still running there (`list_agents`, matching `cwd`).

## 3. Make the workspace

`create_workspace` with `isolation: "worktree"`, `path: {{REPO}}`, `title: "<ID> <short title>"`, and:
- an existing branch: `mode: "checkout-branch"`, `branch: <branch>`;
- a new branch: `mode: "branch-off"`, `branchName: <gitBranchName>`, `baseBranch: "origin/main"`.

Copy untracked local files the work needs (`.env*` and the like) from the root clone into the worktree. If your repo has its own worktree setup script, run that instead. Warn {{NAME}} if no env files landed.
For a new branch, push it right away (`git -C <wt> push -u origin <branch>`) so it exists outside the machine from the start.

## 4. Start the session

`create_agent` in the new `workspaceId`, `provider: "{{SESSION_PROVIDER}}"` (or whatever {{NAME}} names), title `<ID> <short title>`. The initial prompt:

```
You're picking up <ID>: <title> (<issue url>). Branch `<branch>`, worktree <path>. <PR link if any>.

<the handoff comment, verbatim, or "No handoff; this is a fresh start." plus the issue description>

First: read the CLAUDE.md of the directories you'll touch, check `git log --oneline origin/main..HEAD` and `git status`, and how far the branch is behind `origin/main` (`git fetch origin && git rev-list --count HEAD..origin/main`). If it's behind, merging `origin/main` in is the first step, per the Git Workflow rule. Then then tell {{NAME}} in a few lines where it stands and what you'll do first. Wait for their go-ahead before changing code.
When this session ends, run /park.
```

## 5. Update Linear and report

- Move the issue to **In Progress** if it's in Backlog or Todo. Leave review states alone.
- No comment; the handoff comment is enough history.
- Tell {{NAME}}: the workspace title, branch, worktree path, and the one-line "first step" from the handoff. The new session is open in Paseo.
