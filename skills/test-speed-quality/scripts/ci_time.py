#!/usr/bin/env python3
"""Where a repo's pull-request CI time goes, from GitHub Actions. Read-only; needs `gh`.

  ci_time.py -R owner/repo [--workflow NAME] [--days 90] [--sample 5]

Prints, for the slowest pull-request workflow (or --workflow):
  trend   median wall time per week, from first attempts that passed
  waste   commits that ran more than once, reruns, failed and cancelled runs
  jobs    median time per job and step over the newest --sample runs, and the job that decides the wait
  tests   test count and seconds per test, oldest run in the window against the newest
  slow    slowest test files and tests in the newest run's log
  skipped tests the newest run did not run, by file
  retries tests that failed and then passed on a retry, in the --sample green runs, with their error
"""
import argparse, collections, datetime as dt, json, re, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

SETUP = re.compile(r"set up job|checkout|setup|install|cache|initialize containers|post |complete job|upload|download", re.I)
ANSI = re.compile(r"(?:\x1b|\^\[)\[[0-9;]*m")  # gh prints the escape byte as "^["


def gh(*args):
    p = subprocess.run(["gh", *args], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(f"gh {' '.join(args[:4])}: {p.stderr.strip()}")
    return p.stdout


def secs(a, b):
    f = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    return (f(b) - f(a)).total_seconds()


def counts(log):
    """Tests passed per runner: the sum of each runner's own summary lines, and the wall seconds they report."""
    out = {}
    for name, rx in {
        "pytest": r"=+ .*?(\d+) passed.*? in ([\d.]+)s",
        "vitest": r"\bTests\s+(?:\d+ failed \| )?(\d+) passed",
        "playwright": r"^\s*(\d+) passed \(([\d.]+)(ms|s|m)\)",
    }.items():
        hits = re.findall(rx, log, re.M)
        if name == "vitest":
            time = [float(n) * (60 if u == "m" else 1 if u == "s" else .001)
                    for n, u in re.findall(r"\bDuration\s+([\d.]+)(ms|s|m)\b", log)]
            if hits:
                out[name] = (sum(map(int, hits)), sum(time))
        elif hits:
            unit = lambda h: {"ms": .001, "s": 1, "m": 60}[h[2]] if len(h) > 2 else 1
            out[name] = (sum(int(h[0]) for h in hits), sum(float(h[1]) * unit(h) for h in hits))
    return out


PW = re.compile(r"^\s*([✓✘×-])\s+\d+ (?:\[[^\]]+\] )?›\s+(\S+?):\d+:\d+ › (.+?)(?: \(retry #(\d+)\))?(?: \(([\d.]+)(ms|s|m)\))?$", re.M)


def playwright(log):
    """Every try of every Playwright test: (run, mark, file, title, retry, seconds). A log can hold several runs."""
    out = []
    parts = re.split(r"(?m)^Running \d+ tests? using", log)[1:]
    for i, part in enumerate(parts, 1):
        for mark, f, title, retry, t, u in PW.findall(part):
            out.append((f" [run {i}]" if len(parts) > 1 else "", mark, f, title, int(retry or 0), float(t or 0) * {"ms": .001, "s": 1, "m": 60, "": 0}[u]))
    return out


def slow(log):
    files, tests = collections.Counter(), collections.Counter()
    for t, phase, name in re.findall(r"^\s*([\d.]+)s (call|setup|teardown)\s+(\S+)", log, re.M):
        tests[f"{name} ({phase})"] = max(float(t), tests[f"{name} ({phase})"])
        files[name.split("::")[0]] += float(t)
    for name, t in re.findall(r"✓\s+(?:\|?[\w@/-]+\|?\s+)?(\S+\.(?:test|spec)\.\w+) \(\d+ tests?[^)]*\)\s+(\d+)\s?ms", log):
        files[name] += int(t) / 1000
    for run, _, f, title, retry, t in playwright(log):
        files[f + run + (" (retries)" if retry else "")] += t
        tests[f"{f}{run} › {title[:80]}" + (f" (retry {retry})" if retry else "")] = t
    return files.most_common(12), tests.most_common(12)


def skipped(log):
    """Skipped tests: names where the log has them, else the runner's own count."""
    out = collections.Counter(f"{f}{run}" for run, mark, f, *_ in playwright(log) if mark == "-")
    for f, n in re.findall(r"↓\s+(?:\|?[\w@/-]+\|?\s+)?(\S+\.(?:test|spec)\.\w+) \(\d+ tests? \| (\d+) skipped\)", log):
        out[f] += int(n)
    ran = set(re.findall(r"✓\s+(?:\|?[\w@/-]+\|?\s+)?(\S+\.(?:test|spec)\.\w+) \(", log))
    n = sum(int(x) for x in re.findall(r"^=+ .*?(\d+) skipped.*? in [\d.]+s", log, re.M))
    if n:
        out["pytest (add -rs to CI for names)"] = n
    return collections.Counter({f: n for f, n in out.items() if f not in ran})  # skipped in one job, run in another


def retried(log):
    """Tests with a failed try in a green run: {(file, title): its error and locator}."""
    out = {}
    for _, mark, f, title, *_ in playwright(log):
        if mark in "✘×":
            m = re.search(r"\d+\) (?:\[[^\]]+\] )?› " + re.escape(f) + r":\d+:\d+ › " + re.escape(title) + r" ─*\n\s*\n\s*(.+)(?:\n\s*\n\s*Locator:\s*(.+))?", log)
            out[f, title] = " ".join(filter(None, m.groups()))[:130] if m else ""
    for x, y in re.findall(r"^(?:RERUN )?(\S+::\S+) RERUN|^RERUN (\S+::\S+)", log, re.M):
        out[(x or y).split("::")[0], (x or y).split("::")[-1]] = ""
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-R", "--repo", required=True)
    ap.add_argument("--workflow")
    ap.add_argument("--days", type=int, default=90)
    ap.add_argument("--sample", type=int, default=5)
    a = ap.parse_args()
    since = (dt.date.today() - dt.timedelta(days=a.days)).isoformat()
    only = ["--workflow", a.workflow] if a.workflow else []
    runs = json.loads(gh("run", "list", "-R", a.repo, *only, "--event", "pull_request", "--created", f">={since}", "--limit", "1000", "--json",
                         "databaseId,workflowName,conclusion,createdAt,startedAt,updatedAt,attempt,headSha"))
    if not runs:
        sys.exit(f"No pull-request runs in {a.repo} since {since}.")
    if len(runs) == 1000:
        print(f"note: only the newest 1000 runs were read, back to {runs[-1]['createdAt'][:10]}; use --workflow or fewer --days")
    wall = lambda r: secs(r["startedAt"], r["updatedAt"])
    clean = lambda rs: [r for r in rs if r["conclusion"] == "success" and r["attempt"] == 1]
    by = collections.defaultdict(list)
    for r in runs:
        by[r["workflowName"]].append(r)
    med = {w: st.median(map(wall, clean(rs)[:30])) for w, rs in by.items() if clean(rs)}
    print("workflows (median s of the newest 30 clean runs): " + ", ".join(f"{w} {m:.0f}" for w, m in sorted(med.items(), key=lambda x: -x[1])))
    name = a.workflow or max(med, key=med.get)
    rs = by[name]
    ok = clean(rs)
    if not ok:
        sys.exit(f"No clean runs of {name}.")

    print(f"\n== trend: {name}, {len(ok)} clean runs")
    weeks = collections.defaultdict(list)
    for r in ok:
        y, w, _ = dt.date.fromisoformat(r["createdAt"][:10]).isocalendar()
        weeks[dt.date.fromisocalendar(y, w, 1).isoformat()].append(wall(r))
    for w, v in sorted(weeks.items()):
        print(f"  {w}  n={len(v):3}  median {st.median(v):5.0f}  max {max(v):5.0f}")

    shas = collections.Counter(r["headSha"] for r in rs)
    c = collections.Counter(r["conclusion"] for r in rs)
    print(f"\n== waste: {len(rs)} runs for {len(shas)} commits ({len(rs) - len(shas)} repeats), "
          f"{sum(r['attempt'] > 1 for r in rs)} rerun, {c['failure']} failed, {c['cancelled']} cancelled")

    api = lambda r: json.loads(gh("api", f"repos/{a.repo}/actions/runs/{r['databaseId']}/jobs?per_page=100"))["jobs"]
    logs = lambda r: re.sub(r"(?m)^[^\t\n]*\t[^\t\n]*\t\S+Z ?", "", ANSI.sub("", gh("run", "view", str(r["databaseId"]), "-R", a.repo, "--log")))
    with ThreadPoolExecutor(8) as ex:
        jobs = list(ex.map(api, ok[: a.sample]))
        sample = [ex.submit(logs, r) for r in ok[: a.sample]]
        new, old = sample[0], ex.submit(logs, ok[-1])
        agg, steps, last = collections.defaultdict(list), collections.defaultdict(list), collections.Counter()
        for run in jobs:
            run = [j for j in run if j["conclusion"] not in (None, "skipped")]
            last[max(run, key=lambda j: secs(j["started_at"], j["completed_at"]))["name"]] += 1
            for j in run:
                agg[j["name"]].append(secs(j["started_at"], j["completed_at"]))
                for s in j["steps"]:
                    if s["started_at"] and s["completed_at"]:
                        steps[j["name"], s["name"]].append(secs(s["started_at"], s["completed_at"]))
        print(f"\n== jobs: median of {len(jobs)} runs, wall {st.median(map(wall, ok[:a.sample])):.0f} s, "
              f"machine {sum(st.median(v) for v in agg.values()):.0f} s; longest job: " + ", ".join(f"{k} ({v}x)" for k, v in last.items()))
        for j, v in sorted(agg.items(), key=lambda x: -st.median(x[1])):
            mine = {s: st.median(t) for (jj, s), t in steps.items() if jj == j}
            setup = sum(t for s, t in mine.items() if SETUP.search(s))
            print(f"  {st.median(v):5.0f}  {j}  (setup {setup:.0f})")
            for s, t in sorted(mine.items(), key=lambda x: -x[1]):
                if t >= 5:
                    print(f"         {t:5.0f}  {s}")
        for label, r, f in (("oldest", ok[-1], old), ("newest", ok[0], new)):
            try:
                log = f.result()
            except RuntimeError as e:
                print(f"\n== tests: {label} {r['createdAt'][:10]}: no log ({e})")
                continue
            print(f"\n== tests: {label} run {r['databaseId']} {r['createdAt'][:10]}: "
                  + ("; ".join(f"{k} {n} passed in {t:.0f} s wall ({t / n:.2f} s of wall each)" for k, (n, t) in counts(log).items()) or "no pytest, vitest or playwright summary found"))
        try:
            files, tests = slow(new.result())
        except RuntimeError:
            sys.exit("\nThe newest run has no log, so slow tests and retries are unknown.")
        print("\n== slow files, newest run (test seconds)")
        for f, t in files:
            print(f"  {t:6.1f}  {f}")
        print("== slow tests, newest run")
        for n, t in tests:
            print(f"  {t:6.1f}  {n}")
        if not files:
            print("  none in the log: add --durations=30 (pytest), or run the suite locally with a JSON reporter")
        off = skipped(new.result())
        print(f"\n== skipped: {sum(off.values())} tests that ran in no job of the newest run")
        for f, n in off.most_common(12):
            print(f"  {n:4}  {f}")
        hidden, why, read = collections.Counter(), collections.defaultdict(set), 0
        for f in sample:
            try:
                log = f.result()
            except RuntimeError:
                continue
            read += 1
            found = retried(log)
            hidden.update(found.keys())
            for k, e in found.items():
                why[k].add(e)
        print(f"\n== retries: tests that failed, then passed, in {read} green runs")
        for (f, t), n in hidden.most_common(12):
            print(f"  {n}/{read}  {f} › {t}" + "".join(f"\n         {e}" for e in sorted(why[f, t]) if e))
        if not hidden:
            print("  none found (Playwright and pytest-rerunfailures output only)")


main()
