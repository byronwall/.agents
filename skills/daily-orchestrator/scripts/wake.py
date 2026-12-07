#!/usr/bin/env python3
"""Wake the orchestrator thread when a watched PR or branch changes state.

Run it with the Bash tool's run_in_background. It polls `gh` and prints
nothing while nothing changes, so it costs no model tokens. It exits on the
first poll that finds a change, and that exit wakes the thread.

Items:
  srcly#651              PR 651 in byronwall/srcly (owner defaults to byronwall)
  owner/repo#651         PR in another owner's repo
  srcly@fix/some-branch  wake when that branch gets a PR
  notes                  wake when a new Plan Viewer note with `note: open`
                         appears in ~/Projects/planning (reference/notes,
                         tasks/*/notes); notes already open at start are baseline

A PR wakes the thread when its CI on the head commit turns pass or fail, when
it is merged or closed, when it turns CONFLICTING, or when its draft flag
changes. A move to "pending" (a new push) is silent; the pass or fail after
it is not. The first poll is the baseline: a PR that is already green and
waits on Byron stays silent.

A new run kills the previous watcher (pid file), so re-arming replaces it.
Each poll writes a heartbeat file. After 5 failed polls in a row, or after
--hours, it prints why and exits, because silence must not hide a dead watcher.
"""

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

STATE_DIR = Path.home() / ".cache" / "daily-orchestrator"
PID_FILE = STATE_DIR / "wake.pid"
HEARTBEAT = STATE_DIR / "wake-heartbeat.json"
PLANNING = Path.home() / "Projects" / "planning"


def gh_json(args):
    out = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=60)
    # `gh pr checks` exits 8 while checks are pending and 1 when one failed;
    # its JSON is still on stdout.
    if not out.stdout.strip():
        raise RuntimeError(out.stderr.strip() or f"gh {' '.join(args)} gave no output")
    return json.loads(out.stdout)


def parse(item):
    if item == "notes":
        return {"item": item, "kind": "notes"}
    sep = "#" if "#" in item else "@"
    repo, ref = item.split(sep, 1)
    if "/" not in repo:
        repo = f"byronwall/{repo}"
    return {"item": item, "repo": repo, "kind": "pr" if sep == "#" else "branch", "ref": ref}


def ci_bucket(repo, pr):
    checks = gh_json(["pr", "checks", pr, "--repo", repo, "--json", "name,bucket"])
    buckets = {c["bucket"] for c in checks}
    if "fail" in buckets:
        failed = sorted(c["name"] for c in checks if c["bucket"] == "fail")
        return "fail (" + ", ".join(failed) + ")"
    if "pending" in buckets:
        return "pending"
    return "pass" if checks else "none"


def open_notes():
    """Plan Viewer notes whose front matter says `note: open`, by path."""
    found = []
    for path in [*PLANNING.glob("reference/notes/*.md"), *PLANNING.glob("tasks/*/notes/*.md")]:
        head = path.read_text(errors="replace")[:300]
        if head.startswith("---") and "\nnote: open" in head:
            found.append(str(path.relative_to(PLANNING)))
    return sorted(found)


def snapshot(w):
    if w["kind"] == "notes":
        return {"open": open_notes()}
    if w["kind"] == "branch":
        prs = gh_json(["pr", "list", "--repo", w["repo"], "--head", w["ref"],
                       "--state", "all", "--json", "number,state"])
        return {"pr": f"#{prs[0]['number']} {prs[0]['state']}" if prs else "none"}
    pr = gh_json(["pr", "view", w["ref"], "--repo", w["repo"],
                  "--json", "state,isDraft,mergeable"])
    snap = {"state": pr["state"], "draft": pr["isDraft"], "mergeable": pr["mergeable"]}
    if pr["state"] == "OPEN":
        snap["ci"] = ci_bucket(w["repo"], w["ref"])
    return snap


def changes(old, new):
    """Return the changed fields worth a wake, as 'field: old -> new'."""
    out = []
    for key, val in new.items():
        before = old.get(key)
        if key == "open":  # Plan Viewer notes: wake only on a new open note
            added = [n for n in val if n not in (before or [])]
            if added:
                out.append("new open note: " + ", ".join(added))
            continue
        if before == val or val in ("pending", "UNKNOWN"):
            continue
        if key == "mergeable" and val != "CONFLICTING" and before != "CONFLICTING":
            continue
        out.append(f"{key}: {before} -> {val}")
    return out


def replace_previous():
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    if PID_FILE.exists():
        try:
            os.kill(int(PID_FILE.read_text().strip()), signal.SIGTERM)
        except (ProcessLookupError, ValueError, PermissionError):
            pass
    PID_FILE.write_text(str(os.getpid()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("items", nargs="+")
    ap.add_argument("--interval", type=int, default=90, help="seconds between polls")
    ap.add_argument("--hours", type=float, default=12, help="exit after this long")
    args = ap.parse_args()

    watched = [parse(i) for i in args.items]
    replace_previous()
    deadline = time.time() + args.hours * 3600
    base, errors = {}, 0

    while True:
        try:
            snaps = {w["item"]: snapshot(w) for w in watched}
            errors = 0
        except Exception as exc:  # gh or network failure
            errors += 1
            if errors >= 5:
                print(f"WATCHER STOPPED: 5 failed polls in a row; last error: {exc}")
                return 2
            time.sleep(args.interval)
            continue

        HEARTBEAT.write_text(json.dumps({"pid": os.getpid(), "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                         "items": snaps}, indent=1))
        fired = []
        for item, snap in snaps.items():
            if item in base:
                for change in changes(base[item], snap):
                    fired.append(f"{item}  {change}")
            base[item] = snap

        if fired:
            print("WAKE: " + "; ".join(fired))
            rest = [i for i in base if not any(f.startswith(i + " ") for f in fired)]
            print("Still quiet: " + (" ".join(rest) or "none"))
            return 0
        if time.time() > deadline:
            print(f"WATCHER EXPIRED after {args.hours} h with no change; re-arm it if items remain.")
            return 0
        time.sleep(args.interval)


if __name__ == "__main__":
    sys.exit(main())
