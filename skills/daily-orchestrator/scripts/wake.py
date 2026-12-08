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

One watcher runs at a time. The list lives in a file that the watcher reads
each poll. To change the list, run `wake.py --update <items>` in the
foreground: the watcher keeps running, so no exit wakes the thread. A new
item is a baseline on its first poll. A background start while a watcher
runs only rewrites the list.
Each poll writes a heartbeat file with the failure count and the next poll
time, so a reader can tell a watcher that backs off from a dead one.
When a poll fails (network or `gh`), the watcher waits longer before the next
poll: 90 s, then double, up to 10 minutes. A good poll resets the wait to 90 s.
The watcher exits only on an auth failure (`WATCHER STOPPED: auth`) or after
--hours (`WATCHER EXPIRED`).
Set DAILY_ORCH_STATE_DIR to keep the state files in another folder (for tests).
"""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

STATE_DIR = Path(os.environ.get("DAILY_ORCH_STATE_DIR") or Path.home() / ".cache" / "daily-orchestrator")
PID_FILE = STATE_DIR / "wake.pid"
HEARTBEAT = STATE_DIR / "wake-heartbeat.json"
ITEMS_FILE = STATE_DIR / "wake-items.txt"
PLANNING = Path.home() / "Projects" / "planning"


def gh_json(args):
    out = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=60)
    # `gh pr checks` exits 8 while checks are pending and 1 when one failed;
    # its JSON is still on stdout.
    if not out.stdout.strip():
        raise RuntimeError(out.stderr.strip() or f"gh {' '.join(args)} gave no output")
    return json.loads(out.stdout)


def is_auth_error(exc):
    text = str(exc).lower()
    return "401" in text or "gh auth login" in text or "authentication" in text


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


def live_watcher():
    """The pid of a running watcher, or None."""
    try:
        pid = int(PID_FILE.read_text().strip())
        os.kill(pid, 0)
        return pid
    except (FileNotFoundError, ValueError, ProcessLookupError, PermissionError):
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("items", nargs="+")
    ap.add_argument("--update", action="store_true",
                    help="rewrite the running watcher's list and exit; run it in the foreground")
    ap.add_argument("--interval", type=int, default=90, help="seconds between polls")
    ap.add_argument("--max-backoff", type=int, default=600,
                    help="longest wait in seconds after failed polls")
    ap.add_argument("--hours", type=float, default=12, help="exit after this long")
    args = ap.parse_args()
    for i in args.items:
        parse(i)  # fail fast on a bad item
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    running = live_watcher()

    if args.update:
        ITEMS_FILE.write_text("\n".join(args.items) + "\n")
        if running:
            print(f"Updated watcher {running}: {' '.join(args.items)}")
            return 0
        print("No watcher runs. Start one in the background with the same items.")
        return 1
    if running:
        # Replacing a live watcher would end it, and its exit wakes the thread
        # for nothing. Change its list instead.
        ITEMS_FILE.write_text("\n".join(args.items) + "\n")
        print(f"Watcher {running} already runs; its list is now: {' '.join(args.items)}")
        return 0

    ITEMS_FILE.write_text("\n".join(args.items) + "\n")
    PID_FILE.write_text(str(os.getpid()))
    deadline = time.time() + args.hours * 3600
    base, errors, snaps = {}, 0, {}

    def beat(wait, last_error=None):
        now = time.time()
        HEARTBEAT.write_text(json.dumps({
            "pid": os.getpid(),
            "at": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(now)),
            "failures": errors,
            "next_poll": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(now + wait)),
            "last_error": last_error,
            "items": snaps}, indent=1))

    while True:
        items = ITEMS_FILE.read_text().split()
        watched = [parse(i) for i in items]
        base = {k: v for k, v in base.items() if k in items}  # a dropped item is forgotten
        try:
            snaps = {w["item"]: snapshot(w) for w in watched}
            errors = 0
        except Exception as exc:  # gh or network failure
            if is_auth_error(exc):
                print(f"WATCHER STOPPED: auth; run `gh auth login`, then re-arm. Error: {exc}")
                return 2
            if time.time() > deadline:
                print(f"WATCHER EXPIRED after {args.hours} h; last poll failed: {exc}")
                return 0
            errors += 1
            wait = min(args.interval * 2 ** (errors - 1), args.max_backoff)
            beat(wait, str(exc)[:300])
            time.sleep(wait)
            continue

        beat(args.interval)
        fired = []
        for item, snap in snaps.items():
            if item in base:  # an item seen for the first time is its baseline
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
