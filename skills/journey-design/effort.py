"""Effort for each path of a srcly journeys map and its proposals, beside the odds.

Usage: uv run --with pyyaml python effort.py <repo> docs/journeys/<map>.yaml [--scenario <id>]

Fields (srcly skips keys that start with `_`, so they pass `check --strict`):
  step      _time: 2m        active time for one try (units s, m, h, d)
            _wait: 1d        elapsed time waiting on someone else, one round
            _each: 4         the step repeats per item; its time is multiplied (write `p` for all items together)
            _once: true      setup, paid once; reported apart from the per-run cost
            _fail: retry     retry (default): a failed try repeats the step, cost t / p
                             restart: a failure loses the work before it too
                             stop: a failure ends the job; cost is the time spent before it
  scenario  _runs: 3/week    how often the job happens (day, week, month)

A think step (Recall, Work out, Decide, Wait) with no `_time` or `_wait` is an error. Other untimed steps
count 3s (Keystroke-Level Model: about M + P + click). A value the script cannot read is an error.
"""

import re
import sys
from pathlib import Path

import yaml

UNIT = {"s": 1 / 60, "m": 1, "h": 60, "d": 1440, "w": 10080}
PER_MONTH = {"day": 30, "week": 4.33, "month": 1}
THINK = {"Recall", "Work out", "Decide", "Wait"}
QUICK = 3 / 60
errors = []


def dur(value, where):
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([smhdw])\s*", str(value))
    if not m:
        errors.append(f"{where}: cannot read {value!r}; write a number and one of s, m, h, d, w (2m, 1.5h, 1d)")
        return 0.0
    return float(m.group(1)) * UNIT[m.group(2)]


def runs_of(value, where):
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*/\s*(day|week|month)\s*", str(value))
    if not m:
        errors.append(f"{where}: cannot read _runs {value!r}; write 3/week, 1/day or 2/month")
        return None
    return float(m.group(1)) * PER_MONTH[m.group(2)]


def fmt(minutes):
    if minutes < 1:
        return f"{round(minutes * 60)}s"
    if minutes < 120:
        return f"{minutes:.0f}m" if minutes >= 10 else f"{minutes:.1f}m"
    if minutes < 2880:
        return f"{minutes / 60:.1f}h"
    return f"{minutes / 1440:.1f}d"


def walk(path, groups, where):
    """Expected active minutes per run, with failed tries; plus setup, wait, think minutes, switches, odds."""
    per_run = setup = wait = think = 0.0
    spent = 0.0  # one try's time on the steps so far, for restart
    reach = 1.0  # share still on the path, for stop
    odds = 1.0
    switches = 0
    last_group = last_at = None
    fail = None
    uptake = 1.0
    for i, st in enumerate(path.get("steps") or [], 1):
        if st.get("check"):
            continue
        here = f"{where} step {i}"
        verbs = set(st.get("verbs") or [])
        p = st.get("p")
        odds = odds * p if (odds is not None and isinstance(p, (int, float))) else None
        if st.get("outcome") in ("blocked", "wrong-result") and not fail:
            fail = st["outcome"]
        up = st.get("uptake")
        if isinstance(up, dict):
            uptake *= float(up.get("aware", 1)) * float(up.get("chooses", 1))
        # A switch is a move to another group, or between two outside tools (each is its own app).
        at, g = st.get("at"), groups.get(st.get("at"))
        if last_group is not None and (g != last_group or (g == "outside" and at != last_at)):
            switches += 1
        last_group, last_at = g, at
        if "_wait" in st:
            wait += dur(st["_wait"], here)
        if "_time" in st:
            t = dur(st["_time"], here)
        elif verbs & THINK and "_wait" not in st:
            errors.append(f"{here}: a think step ({', '.join(sorted(verbs & THINK))}) needs _time")
            t = 0.0
        else:
            t = QUICK
        each = st.get("_each", 1)
        if not isinstance(each, (int, float)) or each < 1:
            errors.append(f"{here}: _each must be a count of 1 or more, not {each!r}")
            each = 1
        t *= each
        if verbs & THINK:
            think += t
        if st.get("_once"):
            setup += t
            continue
        q = p if isinstance(p, (int, float)) and p > 0 else 1.0
        mode = st.get("_fail", "retry")
        if mode == "retry":
            cost = t / q
        elif mode == "restart":
            cost = t / q + (spent * (1 / q - 1))
        elif mode == "stop":
            cost = t * reach
        else:
            errors.append(f"{here}: _fail is retry, restart or stop, not {mode!r}")
            cost = t / q
        per_run += cost
        spent += t
        reach *= q
    return {"per_run": per_run, "setup": setup, "wait": wait, "think": think, "switches": switches,
            "odds": odds, "fail": fail, "uptake": uptake}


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
    groups = {k: (v or {}).get("group") for k, v in (doc.get("surfaces") or {}).items()}
    proposals = []
    folder = map_path.with_suffix("")
    for f in sorted(folder.glob("*.yaml")) if folder.is_dir() else []:
        prop = yaml.safe_load(f.read_text()) or {}
        groups.update({k: (v or {}).get("group") for k, v in (prop.get("surfaces") or {}).items()})
        proposals.append((f.stem, prop))
    rows, runs, titles = {}, {}, {}
    for sc in doc.get("scenarios") or []:
        sid = sc["id"]
        titles[sid] = sc.get("title", sid)
        if "_runs" in sc:
            runs[sid] = runs_of(sc["_runs"], f"scenario {sid}")
        rows[sid] = [("today", p.get("name", ""), p) for p in sc.get("paths") or []]
    for stem, prop in proposals:
        for sid, paths in (prop.get("paths") or {}).items():
            for p in paths if isinstance(paths, list) else [paths]:
                rows.setdefault(sid, []).append((stem, p.get("name", ""), p))
    out = []
    for sid, paths in rows.items():
        if only and sid != only:
            continue
        rate = runs.get(sid)
        results = [(src, name, walk(p, groups, f"{sid} · {src} · {name}")) for src, name, p in paths]
        today = [r for s, _, r in results if s == "today" and r["odds"] is not None and not r["fail"]]
        base = max(today, key=lambda r: r["odds"]) if today else None
        out.append(f"{sid} · {titles.get(sid, '')}" + (f" · runs {rate:.1f} a month" if rate else " · _runs not set"))
        for src, name, r in results:
            odds = r["fail"] or ("unscored" if r["odds"] is None else f"{r['odds']:.0%}")
            if r["fail"]:
                out.append(f"  {(src + ' · ' + name)[:44]:44} {odds:>12}  no time: the path does not reach the expected result")
                continue
            line = f"  {(src + ' · ' + name)[:44]:44} {odds:>12}  per run {fmt(r['per_run']):>6}"
            line += f"  think {fmt(r['think']):>5}  switches {r['switches']}"
            if r["setup"]:
                line += f"  setup {fmt(r['setup'])} once"
            if r["wait"]:
                line += f"  wait {fmt(r['wait'])}"
            if rate:
                month = r["per_run"] * rate
                line += f"  month {fmt(month)}"
                if src != "today" and r["uptake"] < 1 and base:
                    mixed = rate * (r["uptake"] * r["per_run"] + (1 - r["uptake"]) * base["per_run"])
                    line += f" ({fmt(mixed)} with uptake {r['uptake']:.0%})"
            out.append(line)
        out.append("")
    if errors:
        print("Cannot total effort until these are fixed:", file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        sys.exit(1)
    print("Effort estimates. Per run is the person's active time, with failed tries repeated (t / p per step).")
    print("Month is per run times runs; with uptake mixes in today's best path for those who do not move. Estimates.\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
