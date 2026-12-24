#!/usr/bin/env python3
"""Work out what a rewrite could give each candidate, and what the numbers say to do. ceiling.py candidates.json [--md]

candidates.json is a list. Times are elapsed ms of the WHOLE action, input to output, from a profile:
 {"repo": "srcly", "action": "full scan", "total_ms": 3040, "runs_month": 60,
  "stages": [{"name": "analyzers", "ms": 2700, "kind": "own", "lang": "python", "stays_ms": 220, "speedup": 1},
             {"name": "git", "ms": 70, "kind": "outside"}],
  "memory_mb": 929, "memory_stays_mb": 150, "memory_held": false,
  "fix": {"what": "workers write JSON", "ms": 640, "mb": 529, "basis": "measured"},
  "blocker": ""}
kind      own      = the project's code and the runtime's start: a rewrite replaces it
          outside  = C, SQL, git, the network, another tool, layout and paint: it stays
stays_ms  the native work inside an own stage (a parse in C) and the cost to cross a boundary
speedup   more cores the stage could use than it uses now: 8 for one thread that splits well, 1 if it is parallel already or cannot split
memory_held  true when a process keeps the memory while it waits (a server); false for a short peak
memory_stays_mb  what the new program must still hold (the answer's bytes, the input). Leave it out if you do not know it
blocker   a reason that decides alone: "browser only", "needs the TypeScript checker"

ceiling   the own code costs nothing: total / what stays. Only this number is safe.
likely    own code gets 8x (Python) or 3x (JavaScript) less CPU. Two trials only: srcly 16 to 2 s, gunk-patrol 2.4x and 3.9x.
call      Blood needs 2x over the fix (over today's code when there is no fix) and 100 ms a run or 30 minutes a month, or half
          the memory and 200 MB less. A fix needs 1.5x. The call is where to look first, not a verdict: read the profile.
"""
import json, sys

LESS_CPU = {"python": 8, "js": 3}


def work_out(c):
    own = [s for s in c["stages"] if s["kind"] == "own"]
    given = sum(s["ms"] for s in c["stages"])
    if not .8 <= given / c["total_ms"] <= 1.05: sys.exit(f"{c['repo']} {c['action']}: the stages add up to {given} of {c['total_ms']} ms. Overlapping or missing stages give a false ceiling.")
    if bad := [s["name"] for s in c["stages"] if s["kind"] not in ("own", "outside")]: sys.exit(f"{c['action']}: kind must be own or outside: {bad}")
    fixed = c["total_ms"] - sum(s["ms"] for s in own) + sum(s.get("stays_ms", 0) for s in own)
    likely = fixed + sum((s["ms"] - s.get("stays_ms", 0)) / LESS_CPU[s["lang"]] / s.get("speedup", 1) for s in own)
    fix = c.get("fix") or {}
    best = min(c["total_ms"], fix.get("ms") or c["total_ms"])  # the rival is the improved original, not today's code
    month = lambda a, b: (a - b) * c.get("runs_month", 0) / 60000
    noticed = lambda a, b, times: a / b >= times and (a - b >= 100 or month(a, b) >= 30)
    mem, stays = c.get("memory_mb"), c.get("memory_stays_mb")
    after_fix = min(mem, fix.get("mb") or mem) if mem else None
    memory_pays = bool(mem and stays and after_fix / stays >= 2 and after_fix - stays >= 200)
    fix_pays = noticed(c["total_ms"], best, 1.5) or bool(mem and fix.get("mb") and mem / fix["mb"] >= 1.5 and mem - fix["mb"] >= 200)
    if c.get("blocker"): call, why = ("fix" if fix_pays else "leave"), c["blocker"]
    elif noticed(best, likely, 2) or memory_pays:
        call = "fix, then Blood" if fix_pays else "Blood"
        why = " and ".join(w for w, on in (("time", noticed(best, likely, 2)), ("held memory" if c.get("memory_held") else "peak memory", memory_pays)) if on)
    elif fix_pays: call, why = "fix", "the fix takes most of it"
    elif c["total_ms"] / max(fixed, .001) < 1.5: call, why = "leave", f"ceiling {c['total_ms'] / fixed:.2f}x"
    else: call, why = "leave", f"likely {best / likely:.1f}x, {best - likely:.0f} ms a run, {month(best, likely):.0f} min a month" if c.get("runs_month") else f"likely {best / likely:.1f}x, {best - likely:.0f} ms a run"
    return dict(c, ceiling=round(c["total_ms"] / max(fixed, .001), 2), likely_ms=round(likely, 1), saved_min_month=round(month(c["total_ms"], likely), 1), fix_saved_min_month=round(month(c["total_ms"], best), 1), call=call, why=why)


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"): sys.exit(__doc__)
    rows = [work_out(c) for c in json.load(open(sys.argv[1]))]
    order = ["Blood", "fix, then Blood", "fix", "leave"]
    rows.sort(key=lambda r: (order.index(r["call"]), -r["saved_min_month"]))
    t = lambda ms: "-" if ms is None else f"{ms / 1000:.2f} s" if ms >= 1000 else f"{ms:.3g} ms"
    md = "--md" in sys.argv
    if md: print("| Repo | Action | Now | Ceiling | Likely | After the fix | Runs/month | Memory: now, after fix, must stay | Call |\n|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        f = r.get("fix") or {}
        m = " / ".join(str(x) if x else "-" for x in (r.get("memory_mb"), f.get("mb"), r.get("memory_stays_mb"))) + " MB" if r.get("memory_mb") else "-"
        cells = [r["repo"], r["action"], t(r["total_ms"]), ">100x" if r["ceiling"] > 100 else f"{r['ceiling']}x", t(r["likely_ms"]), f"{t(f.get('ms'))}{' (' + f['basis'] + ')' if f.get('ms') else ''}", str(r.get("runs_month", "-")), m, f"{r['call']}: {r['why']}"]
        print("| " + " | ".join(cells) + " |" if md else "\n".join([f"{r['repo']} · {r['action']}: {cells[-1]}", f"    now {cells[2]}, ceiling {cells[3]}, likely {cells[4]}, after the fix {cells[5]}, runs/month {cells[6]}, memory {m}"]))
