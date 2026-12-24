#!/usr/bin/env python3
"""Keeps timings apart from other heavy work on this machine, across sessions.

  gate.py time <cmd...>   runs alone: waits for every other gated command, and blocks new ones
  gate.py work <cmd...>   shares with other `work`, never with a `time`

The locks are the ones the perf-lab skill uses, one set for the whole machine. GATE_LOCK names another lock file.
It waits as long as it must, and says who holds the lock: run a `time` in the background. Keep a `time` hold under
about 90 seconds, and try a new script under `work` first, so that a slow script does not block other sessions.
"""
import fcntl, os, subprocess, sys, time

if len(sys.argv) < 3 or sys.argv[1] not in ("time", "work"):
    sys.exit(__doc__)
main = os.environ.get("GATE_LOCK") or os.path.expanduser("~/.cache/perf-lab.lock")
os.makedirs(os.path.dirname(main), exist_ok=True)
alone = sys.argv[1] == "time"


def take(path, how):
    f = open(path, "a")  # never truncate: another session may own the file
    try:
        fcntl.flock(f, how | fcntl.LOCK_NB)
    except BlockingIOError:
        a = time.time()
        pids = [p for p in subprocess.run(["lsof", "-t", path], capture_output=True, text=True).stdout.split() if p != str(os.getpid())]
        who = subprocess.run(["ps", "-o", "pid=,etime=,command=", "-p", ",".join(pids)], capture_output=True, text=True).stdout if pids else ""
        print("gate: waiting. These have the lock open (holders and others that wait):\n" + "\n".join("  " + x[:160] for x in who.splitlines()), file=sys.stderr, flush=True)
        fcntl.flock(f, how)
        print(f"gate: waited {time.time() - a:.0f} s", file=sys.stderr, flush=True)
    return f


# The same order as perf-lab: timings against timings first, then against heavy work.
held = [take(os.path.join(os.path.dirname(main), "perf-lab-timing.lock"), fcntl.LOCK_EX)] if alone and not os.environ.get("GATE_LOCK") else []
held.append(take(main, fcntl.LOCK_EX if alone else fcntl.LOCK_SH))
sys.exit(subprocess.call(sys.argv[2:]))
