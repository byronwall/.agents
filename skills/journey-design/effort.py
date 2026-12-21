"""Sum each path's effort from `time:` notes in a srcly journeys map and its proposals.

Usage: uv run --with pyyaml python effort.py <repo> docs/journeys/<map>.yaml [--scenario <id>]

A step's note holds `time: 2m active` (the person's own time) or `time: 1d wait` (elapsed, waiting on
someone else); both may appear, comma-separated. Units: s, m, h, d. A scenario's note holds
`runs: 3 per week` (day, week or month). Steps with no time count as quick (seconds) and are counted.
"""

import re
import sys
from pathlib import Path

import yaml

TIME = re.compile(r"(\d+(?:\.\d+)?)\s*(s|m|h|d)\s+(active|wait)")
RUNS = re.compile(r"runs:\s*(\d+(?:\.\d+)?)\s*(?:per|a|/)\s*(day|week|month)")
MIN = {"s": 1 / 60, "m": 1, "h": 60, "d": 1440}
PER_MONTH = {"day": 30, "week": 4.33, "month": 1}


def fmt(minutes):
    if minutes < 1:
        return f"{round(minutes * 60)}s"
    if minutes < 120:
        return f"{minutes:.0f}m"
    if minutes < 2880:
        return f"{minutes / 60:.1f}h"
    return f"{minutes / 1440:.1f}d"


def walk(path):
    active = wait = 0.0
    quick = 0
    odds = 1.0
    fail = None
    for st in path.get("steps") or []:
        if st.get("check"):
            continue
        p = st.get("p")
        odds = odds * p if (odds is not None and isinstance(p, (int, float))) else None
        if st.get("outcome") in ("blocked", "wrong-result") and not fail:
            fail = st["outcome"]
        found = TIME.findall(str(st.get("note") or ""))
        if not any(kind == "active" for _, _, kind in found):
            quick += 1
        for n, unit, kind in found:
            if kind == "active":
                active += float(n) * MIN[unit]
            else:
                wait += float(n) * MIN[unit]
    return active, wait, quick, odds, fail


def main():
    args = sys.argv[1:]
    only = None
    if "--scenario" in args:
        i = args.index("--scenario")
        only = args[i + 1]
        del args[i : i + 2]
    repo, map_rel = Path(args[0]), args[1]
    map_path = repo / map_rel
    doc = yaml.safe_load(map_path.read_text())
    rows = {}  # scenario id -> list of (label, path)
    runs = {}
    titles = {}
    for sc in doc.get("scenarios") or []:
        titles[sc["id"]] = sc.get("title", sc["id"])
        m = RUNS.search(str(sc.get("note") or ""))
        if m:
            runs[sc["id"]] = float(m.group(1)) * PER_MONTH[m.group(2)]
        rows[sc["id"]] = [(f"today · {p.get('name', '')}", p) for p in sc.get("paths") or []]
    folder = map_path.with_suffix("")
    for f in sorted(folder.glob("*.yaml")) if folder.is_dir() else []:
        prop = yaml.safe_load(f.read_text()) or {}
        for sid, paths in (prop.get("paths") or {}).items():
            for p in paths if isinstance(paths, list) else [paths]:
                rows.setdefault(sid, []).append((f"{f.stem} · {p.get('name', '')}", p))
    print("Effort estimates from `time:` notes. Active is the person's own time on a successful try;")
    print("per success divides it by the path's odds (a failed try costs about a full try). Estimates, not measurements.\n")
    for sid, paths in rows.items():
        if only and sid != only:
            continue
        rate = runs.get(sid)
        head = f"{sid} · {titles.get(sid, '')}"
        print(head + (f" · runs {rate:.1f} a month" if rate else " · runs: not set"))
        for label, p in paths:
            active, wait, quick, odds, fail = walk(p)
            odds_s = fail or ("unscored" if odds is None else f"{odds:.0%}")
            if not active and not wait:
                print(f"  {label[:46]:46} {odds_s:>12}  untimed: no `time:` notes")
                continue
            per = "—" if (fail or not odds) else fmt(active / odds)
            month = f"{fmt(active * rate)}/month" if rate else ""
            print(f"  {label[:46]:46} {odds_s:>12}  active {fmt(active):>6}  wait {fmt(wait):>6}  per success {per:>6}  {month:>12}  {quick} quick steps")
        print()


if __name__ == "__main__":
    main()
