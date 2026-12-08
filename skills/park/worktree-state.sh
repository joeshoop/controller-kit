#!/usr/bin/env bash
# worktree-state.sh <worktree-path> — print what parking this worktree would have to save or stop.
set -euo pipefail
wt=$(cd "${1:-.}" && git rev-parse --show-toplevel)
branch=$(git -C "$wt" symbolic-ref --quiet --short HEAD || echo DETACHED)
echo "worktree=$wt"
echo "branch=$branch"
echo "dirty=$(git -C "$wt" status --porcelain | wc -l | tr -d ' ')"
if git -C "$wt" rev-parse --verify --quiet "origin/$branch" >/dev/null; then
  echo "unpushed=$(git -C "$wt" rev-list --count "origin/$branch..HEAD")"
else
  echo "unpushed=no-remote-branch"
fi
echo "ahead_of_main=$(git -C "$wt" rev-list --count origin/main..HEAD)"
echo "--- untracked (not ignored)"
git -C "$wt" ls-files --others --exclude-standard | head -40
echo "--- processes with cwd inside the worktree (excluding the calling session's own tree)"
ancestors=" "; a=$$; while [ "$a" -gt 1 ]; do ancestors="$ancestors$a "; a=$(ps -o ppid= -p "$a" | tr -d ' '); done
in_session() { local x=$1; while [ -n "$x" ] && [ "$x" -gt 1 ]; do case "$ancestors" in *" $x "*) return 0;; esac; x=$(ps -o ppid= -p "$x" 2>/dev/null | tr -d ' '); done; return 1; }
lsof -a -d cwd -Fpn 2>/dev/null | awk -v root="$wt" '/^p/{pid=substr($0,2)} /^n/{p=substr($0,2); if (p==root || index(p, root"/")==1) print pid}' | sort -u | while read -r pid; do
  in_session "$pid" && continue
  cmd=$(ps -p "$pid" -o command= 2>/dev/null | cut -c1-140)
  [ -n "$cmd" ] && printf '%s %s\n' "$pid" "$cmd"
done
