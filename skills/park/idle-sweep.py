#!/usr/bin/env python3
"""After hours (weekdays from PARK_END_OF_DAY_HOUR, weekends), nudge Paseo sessions idle in a worktree to park themselves. Run by launchd; --dry-run lists what it would nudge."""
import json, os, subprocess, sys
from datetime import datetime, timedelta, timezone

IDLE_HOURS = float(os.environ.get("PARK_IDLE_HOURS", "1"))
END_OF_DAY_HOUR = int(os.environ.get("PARK_END_OF_DAY_HOUR", "15"))
RENUDGE_HOURS = 24
HOME = os.path.expanduser("~")
STATE_DIR = os.path.join(HOME, ".claude", "park")
STATE = os.path.join(STATE_DIR, "nudged.json")
LOG = os.path.join(STATE_DIR, "idle-sweep.log")
WORKTREE_ROOTS = (os.path.join(HOME, ".paseo", "worktrees") + "/", os.path.expanduser("{{REPO}}/.claude/worktrees") + "/")
OPT_OUT_LABEL = "park=never"
PROMPT = (
    "Auto-park: this session has been idle for over {hours:g} hours. Run the `park` skill in unattended mode "
    "(see its 'Unattended' section): save the work, write the handoff, and tear down only if every safety check passes. "
    "If anything needs {{NAME}}, stop before teardown and say what in one line."
)


def paseo(*args):
    out = subprocess.run(["paseo", *args, "--json"], capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise RuntimeError(f"paseo {' '.join(args)}: {out.stderr.strip()}")
    return json.loads(out.stdout or "null")


def branch_of(cwd):
    r = subprocess.run(["git", "-C", cwd, "symbolic-ref", "--quiet", "--short", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def log(msg):
    os.makedirs(STATE_DIR, exist_ok=True)
    line = f"{datetime.now().isoformat(timespec='seconds')} {msg}"
    print(line)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def after_hours(local):
    return local.weekday() >= 5 or local.hour >= END_OF_DAY_HOUR or local.hour < 6


def main(dry_run):
    now = datetime.now(timezone.utc)
    if not after_hours(datetime.now()) and "--any-time" not in sys.argv:
        if dry_run:
            print(f"work hours (before {END_OF_DAY_HOUR}:00 on a weekday): nothing parks")
        return
    nudged = json.load(open(STATE)) if os.path.exists(STATE) else {}
    opted_out = {a["id"] for a in paseo("ls", "-g", "--label", OPT_OUT_LABEL) or []}
    for a in paseo("ls", "-g") or []:
        d = paseo("inspect", a["id"])
        cwd, updated = d.get("Cwd") or "", datetime.fromisoformat(d["UpdatedAt"].replace("Z", "+00:00"))
        idle = now - updated
        reason = (
            "archived" if d.get("Archived")
            else "worktree gone" if cwd.startswith(WORKTREE_ROOTS) and not os.path.isdir(cwd)
            else "not idle" if d.get("Status") != "idle"
            else "subagent" if d.get("ParentAgentId")
            else "waiting on a permission" if d.get("PendingPermissions")
            else "opted out" if a["id"] in opted_out
            else "not in a worktree" if not cwd.startswith(WORKTREE_ROOTS)
            else "on main or detached" if branch_of(cwd) in ("", "main")
            else f"idle {idle.total_seconds() / 3600:.1f}h" if idle < timedelta(hours=IDLE_HOURS)
            else "nudged recently" if a["id"] in nudged and now - datetime.fromisoformat(nudged[a["id"]]) < timedelta(hours=RENUDGE_HOURS)
            else None
        )
        if reason == "worktree gone" and d.get("Status") in ("idle", "closed", "error"):
            if dry_run:
                print(f"ARCHIVE {a['shortId']} {a['name'][:40]!r}: worktree gone, {d.get('Status')}")
            else:
                subprocess.run(["paseo", "archive", a["id"]], check=True, capture_output=True, timeout=60)
                log(f"archived {a['shortId']} {a['name']!r}: worktree {cwd} gone")
            continue
        if reason:
            if dry_run:
                print(f"skip  {a['shortId']} {a['name'][:40]!r}: {reason}")
            continue
        if dry_run:
            print(f"NUDGE {a['shortId']} {a['name'][:40]!r}: idle {idle.total_seconds() / 3600:.1f}h, {cwd}")
            continue
        subprocess.run(["paseo", "send", a["id"], "--no-wait", "--prompt", PROMPT.format(hours=IDLE_HOURS)], check=True, timeout=60)
        nudged[a["id"]] = now.isoformat()
        log(f"nudged {a['shortId']} {a['name']!r} idle {idle.total_seconds() / 3600:.1f}h {cwd}")
    if not dry_run:
        os.makedirs(STATE_DIR, exist_ok=True)
        json.dump(nudged, open(STATE, "w"), indent=1)


if __name__ == "__main__":
    try:
        main("--dry-run" in sys.argv)
    except Exception as e:
        log(f"error: {e}")
        sys.exit(1)
