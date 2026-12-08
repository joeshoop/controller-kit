<!-- The prompt for a Paseo heartbeat on the Controller session (a schedule that prompts an existing agent).
     Easiest: ask the Controller "create a heartbeat on yourself, cron 45 7 * * 1-5, timezone {{TIMEZONE}}, with this prompt"
     and paste the text below; it uses the Paseo MCP `create_heartbeat` tool. -->

Morning plan.

1. {{BRIEFING_STEP}}
2. Add the code side: my open PRs and any check failures, `git worktree list` in {{REPO}}, Paseo workspaces and agents (flag any that need attention), and issues parked since yesterday (newest `**Parked**` comments).
3. Reconcile per the issue-tracker rule in ~/.claude/CLAUDE.md. Fix statuses that plainly contradict the facts (a live session means In Progress; a parked issue with no session means Todo; a merged PR means done), and list each fix. Report every other mismatch as a question, not a change.
4. Group the work by thread (parent issue): one line on where each thread stands, then what's waiting on me.
5. End with **Up next**: 3 to 5 items ranked per ~/.claude/controller/up-next.md (the one home for the ranking rule), top two marked "start now", each with one line on why now. Offer to spawn them via `resume`.

Keep it short, link every PR and issue with its title, and beep (`osascript -e beep`) when it's ready.
