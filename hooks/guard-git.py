#!/usr/bin/env python3
"""Claude Code PreToolUse(Bash) and Hermes pre_tool_call(terminal) guard: blocks git commands that can destroy uncommitted work or orphan HEAD."""
import json
import os
import shlex
import subprocess
import sys

SEPARATORS = {";", "&&", "||", "|", "&", "\n", "(", ")"}


def git(cwd, *args):
    r = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def dirty(cwd, paths=()):
    code, out = git(cwd, "status", "--porcelain", "--untracked-files=no", "--", *paths)
    return code == 0 and out != ""


def is_local_branch(cwd, name):
    return git(cwd, "show-ref", "--verify", "--quiet", f"refs/heads/{name}")[0] == 0


def orphaned_commits(cwd, target):
    """Non-merge commits reachable from HEAD that the target, remotes, tags and other branches all lack."""
    code, current = git(cwd, "symbolic-ref", "--quiet", "HEAD")
    _, refs = git(cwd, "for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes", "refs/tags")
    keep = [r for r in refs.splitlines() if r and r != (current if code == 0 else None)]
    code, out = git(cwd, "rev-list", "--no-merges", "--abbrev-commit", "HEAD", "--not", target, *keep)
    if code != 0:
        return ["(could not resolve target)"]
    return out.splitlines()


def segments(command):
    lex = shlex.shlex(command, posix=True, punctuation_chars=";&|()")
    lex.whitespace_split = True
    lex.commenters = ""
    seg = []
    for tok in lex:
        if tok in SEPARATORS or set(tok) <= set(";&|()"):
            if seg:
                yield seg
            seg = []
        else:
            seg.append(tok)
    if seg:
        yield seg


def has_flag(args, *names, letters=""):
    for a in args:
        if a in names:
            return True
        if letters and a.startswith("-") and not a.startswith("--") and any(c in a[1:] for c in letters):
            return True
    return False


def split_dashdash(args):
    if "--" in args:
        i = args.index("--")
        return args[:i], args[i + 1 :]
    return args, []


def positional(args):
    return [a for a in args if not a.startswith("-")]


def stash_drop_risk(cwd, refs):
    """None when every file the entry changes matches one branch or remote ref, whitespace aside."""
    if len(refs) != 1 or "$" in refs[0] or "`" in refs[0]:
        return "git stash drop needs one literal stash@{n} so the guard can check it's saved"
    code, sha = git(cwd, "rev-parse", "--verify", "--quiet", f"{refs[0]}^{{commit}}")
    _, listed = git(cwd, "stash", "list", "--format=%H")
    if code != 0 or sha not in listed.splitlines():
        return f"{refs[0]} is not a stash entry"
    parts = [(sha, f"{sha}^1")]
    if git(cwd, "rev-parse", "--verify", "--quiet", f"{sha}^3")[0] == 0:
        parts.append((f"{sha}^3", "4b825dc642cb6eb9a060e54bf8d69288fbee4904"))
    changed = []
    for tree, base in parts:
        _, out = git(cwd, "diff", "--name-only", base, tree)
        if out:
            changed.append((tree, out.splitlines()))
    if not changed:
        return None
    _, refs_out = git(cwd, "for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes")
    refs_all = refs_out.splitlines()
    wanted = [(tree, f) for tree, files in changed for f in files]
    specs = [f"{tree}:{f}" for tree, f in wanted] + [f"{r}:{f}" for r in refs_all for _, f in wanted]
    r = subprocess.run(["git", "-C", cwd, "cat-file", "--batch-check=%(objectname)"], input="\n".join(specs) + "\n", capture_output=True, text=True)
    blobs = [line.split()[0] if not line.endswith("missing") else None for line in r.stdout.splitlines()]
    if len(blobs) != len(specs):
        return f"could not check whether {refs[0]} is saved"
    norm = {}

    def squash(blob):
        if blob is None:
            return None
        if blob not in norm:
            out = subprocess.run(["git", "-C", cwd, "cat-file", "blob", blob], capture_output=True).stdout
            norm[blob] = b"".join(out.split())
        return norm[blob]

    n = len(wanted)
    mine = blobs[:n]
    for i in range(len(refs_all)):
        theirs = blobs[n + i * n : n + (i + 1) * n]
        if all(a == b or squash(a) == squash(b) for a, b in zip(mine, theirs)):
            return None
    count = sum(len(files) for _, files in changed)
    return f"{refs[0]} holds changes to {count} file(s) that no branch or remote has; save them first"


def check(sub, args, cwd):
    if sub == "reset" and has_flag(args, "--hard", "--merge", "--keep"):
        if has_flag(args, "--hard") and dirty(cwd):
            return "git reset --hard discards uncommitted changes; commit first, or use --keep, which refuses to lose them"
        targets = positional(split_dashdash(args)[0])
        lost = orphaned_commits(cwd, targets[0] if targets else "HEAD")
        if lost:
            return f"git reset would drop {len(lost)} commit(s) not on any remote or other branch ({', '.join(lost[:3])})"
        return None

    if sub == "clean" and has_flag(args, "--force", letters="f") and not has_flag(args, "--dry-run", letters="n"):
        return "git clean -f deletes untracked files"

    if sub == "stash":
        action = args[0] if args else "push"
        if action in ("list", "show", "apply", "branch", "create", "store"):
            return None
        if action == "push" and has_flag(args, "--message", letters="m"):
            return None
        if action == "drop":
            return stash_drop_risk(cwd, positional(args[1:]))
        return f"git stash {action} touches the stash shared by every worktree; commit WIP instead, or `git stash push -u -m <unique-tag>` and apply by SHA"

    if sub == "push" and (
        has_flag(args, "--force", "--force-with-lease", "--force-if-includes", letters="f")
        or any(a.startswith("+") or a.startswith("--force-with-lease=") for a in args)
    ):
        return "force-push rewrites the remote branch"

    if sub == "worktree" and args[:1] == ["remove"] and has_flag(args[1:], "--force", letters="f"):
        return "git worktree remove --force deletes uncommitted work in that worktree"

    if sub == "restore":
        if has_flag(args, "--staged", letters="S") and not has_flag(args, "--worktree", letters="W"):
            return None
        _, paths = split_dashdash(args)
        paths = paths or positional(args)
        if dirty(cwd, paths or ["."]):
            return f"git restore would discard uncommitted changes in {' '.join(paths) or '.'}"
        return None

    if sub == "checkout":
        if has_flag(args, "--force", letters="f"):
            return "git checkout -f discards uncommitted changes"
        before, paths = split_dashdash(args)
        if paths:
            if dirty(cwd, paths):
                return f"git checkout -- {' '.join(paths)} would overwrite uncommitted changes in those paths"
            return None
        if has_flag(before, "-b", "-B", "--orphan"):
            return None
        targets = positional(before)
        if not targets:
            return None
        target = targets[0]
        if target != "-" and not is_local_branch(cwd, target):
            if git(cwd, "rev-parse", "--verify", "--quiet", f"{target}^{{commit}}")[0] == 0:
                return f"git checkout {target} would detach HEAD from the branch; to read a file from it use `git show {target}:<path>` or `git checkout {target} -- <path>`"
            if dirty(cwd, targets):
                return f"git checkout {' '.join(targets)} would discard uncommitted changes in those paths"
            return None
        if dirty(cwd):
            return f"switching to {target} with uncommitted changes; commit first"
        return None

    if sub == "switch":
        if has_flag(args, "--discard-changes", "--force", letters="f"):
            return "git switch --discard-changes discards uncommitted changes"
        if has_flag(args, "-c", "-C", "--create", "--force-create", "--orphan"):
            return None
        if dirty(cwd):
            return "switching branches with uncommitted changes; commit first"
        return None

    if sub in ("pull", "rebase", "merge"):
        if has_flag(args, "--continue", "--abort", "--quit", "--skip") and sub != "pull":
            if "--abort" in args and dirty(cwd):
                return f"git {sub} --abort throws away the in-progress resolution"
            return None
        if dirty(cwd):
            return f"git {sub} with uncommitted changes; commit first (a WIP commit is fine)"
    return None


def main():
    data = json.load(sys.stdin)
    command = (data.get("tool_input") or {}).get("command") or ""
    if "git" not in command:
        return
    hermes = data.get("hook_event_name") == "pre_tool_call"
    cwd = (data.get("tool_input") or {}).get("workdir") or data.get("cwd") or os.getcwd()
    try:
        segs = list(segments(command))
    except ValueError:
        return
    for seg in segs:
        while seg and "=" in seg[0] and not seg[0].startswith("-"):
            seg = seg[1:]
        if not seg:
            continue
        if seg[0] == "cd" and len(seg) > 1:
            cwd = os.path.join(cwd, os.path.expanduser(seg[1]))
            continue
        if os.path.basename(seg[0]) != "git":
            continue
        args, here = seg[1:], cwd
        while args and args[0].startswith("-"):
            opt = args.pop(0)
            if opt == "-C" and args:
                here = os.path.join(here, os.path.expanduser(args.pop(0)))
            elif opt in ("-c", "--git-dir", "--work-tree", "--namespace") and args:
                args.pop(0)
        if not args:
            continue
        reason = check(args[0], args[1:], here)
        if reason:
            message = f"guard-git: blocked `{' '.join(seg)}`: {reason}. If this is really intended, stop and ask the user to run it or approve it."
            if hermes:
                print(json.dumps({"decision": "block", "reason": message}))
                return
            print(json.dumps({
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": message,
                }
            }))
            return


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"guard-git error (allowing): {e}", file=sys.stderr)
