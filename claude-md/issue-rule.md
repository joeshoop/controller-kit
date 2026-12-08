<!-- Paste into ~/.claude/CLAUDE.md. Every session reads it, so issue sessions and the Controller follow the same rule. -->

## {{TRACKER}} ({{REPO_NAME}} repo)

When working in {{REPO}}, keep the corresponding issue up to date. The work almost always maps to an issue, usually named in the branch (e.g. `abc-123-fix-footer`).

- Identify the issue from the branch name; if it's ambiguous, ask before updating anything.
- **The issue is the unit of work; everything else is derived or disposable.** One issue = one branch = one PR. Worktrees and sessions are scratch space that exist only while the issue is being worked; they never hold state that isn't also on the branch or the issue.
- **Status follows the facts:** live session → **In Progress**; PR open and not draft → **{{REVIEW_STATE}}**; merged → **{{DONE_STATE}}**; parked → **Todo**. Set it to match, don't track it separately.
- **Related issues share a parent**, so one thread of work reads as one thread.
- When a PR is opened, add one concise comment summarizing what changed and link the PR.
- **A controller session only reconciles:** it reports and fixes places where branches, PRs, sessions and the tracker disagree, and spawns or archives sessions. It holds no state of its own.
- Keep it low-noise: one update per meaningful milestone, not per commit. Never invent status; if unsure what to write, ask.
- **One issue, one worktree, one session.** Branch work on an issue opens through the `resume` skill and closes through `park`. Match plain language ("let's work on ABC-123", "park this"). If a session drifts onto a different issue, offer to `resume` it in its own session instead of switching.

## Git

- **Uncommitted work is never touched.** No `pull`, `rebase`, `merge`, `checkout` of another branch, or `stash pop` while the tree is dirty. Commit first; a WIP commit is fine.
- **New work starts from a fresh `origin/main`:** `git fetch origin` right before branching.
- **Before every push:** fetch; fast-forward from the remote branch (stop and ask if you can't); if behind `origin/main`, merge it in (no rebase on a pushed branch) and rerun checks.
- Never force-push without asking.
