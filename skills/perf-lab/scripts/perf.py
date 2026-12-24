#!/usr/bin/env python3
"""perf: measure, profile and draw a performance change. macOS, Python 3.11 or later, nothing to install.

  perf.py run FOLDER --arm before='CMD' --arm after='CMD' [--input NAME=VALUE ...] [--rounds 10]
      Times every arm on every input, interleaved, and checks that the output is the same. The first arm is the base.
      In CMD, {input} is the input's value and {out} is a file the command may write its output to.
      --inputs 'GLOB' makes one input of each file, and adds a row for all of them together.
      The output compared is {out} if CMD uses it, else stdout. A stdout line `PERF {"name": 1.2}` adds your own numbers.
  perf.py stacks FOLDER [--arm NAME ...] [--input NAME]
      Records CPU stacks of each arm, for the flame graphs and the worker timeline. Not for timing: it slows the program.
      --stage NAME=REGEX puts each stack in the first stage whose pattern is in any of its functions or files.
      --profile FILE takes a .cpuprofile or a saved Chrome trace in place of a new recording.
  perf.py report FOLDER          Writes FOLDER/report.html, one page that needs no network. --stage groups the stacks again.
  perf.py check FOLDER --canon 'FILTER'
      Compares the outputs again with a filter (stdin to stdout) that removes what may differ. It times nothing again.
  perf.py show FOLDER            Prints the results table again.
  perf.py commits FOLDER --repo PATH --range A..B --cmd 'CMD' [--build 'CMD'] [--find]
      Times commits, each in its own worktree. --find bisects to the commit with the largest step.
  perf.py add FOLDER --runs FILE.jsonl [--arm-key lane --input-key corpus ...]
      Brings in rows that another script measured.
  perf.py wait -- CMD            Runs heavy work (a build, a test suite) that must not overlap a timing.
"""
import argparse, fcntl, glob, hashlib, json, math, os, platform, random, shlex, statistics as st, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
LOCK = Path.home() / ".cache/perf-lab.lock"


def lock(kind, limit=300):
    """Two locks for the whole Mac. A timing always waits for another timing. It waits at most `limit` seconds for heavy
    work (`perf.py wait`, or another script that shares LOCK), then runs: the cores that others used are recorded anyway."""
    LOCK.parent.mkdir(exist_ok=True)
    timing, work = open(LOCK.with_name("perf-lab-timing.lock"), "w"), open(LOCK, "w")
    def take(f, how, limit, what):
        t, told = time.time(), False
        while True:
            try: fcntl.flock(f, how | fcntl.LOCK_NB); return
            except BlockingIOError: pass
            if not told: told = True; print(f"waiting for {what} to finish ...", file=sys.stderr, flush=True)
            if time.time() - t > limit: print(f"{what} still runs after {limit} s. Timing beside it: look at 'other cores' in the results.", file=sys.stderr); return
            time.sleep(0.5)
    if kind == fcntl.LOCK_EX: take(timing, kind, math.inf, "another timing")
    take(work, kind, limit if kind == fcntl.LOCK_EX else math.inf, "heavy work" if kind == fcntl.LOCK_EX else "a timing")
    return timing, work


def pair(s):
    k, eq, v = s.partition("=")
    if not eq or not k or not v: sys.exit(f"expected NAME=VALUE, got {s!r}")
    return k, v


def load(folder):
    folder = Path(folder)
    if not (folder / "meta.json").exists(): sys.exit(f"{folder} has no meta.json. Start with: perf.py run {folder} --arm ...")
    meta = json.loads((folder / "meta.json").read_text())
    p = folder / "runs.jsonl"
    return folder, meta, [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def save(folder, meta): (folder / "meta.json").write_text(json.dumps(meta, indent=1) + "\n")


def machine():
    s = lambda k: subprocess.run(["sysctl", "-n", k], capture_output=True, text=True).stdout.strip()
    return dict(cpu=s("machdep.cpu.brand_string"), cores=os.cpu_count(), memory_gb=round(int(s("hw.memsize")) / 2**30), os="macOS " + platform.mac_ver()[0])


def command(cmd, value, out): return cmd.replace("{input}", shlex.quote(value or "")).replace("{out}", shlex.quote(str(out)))


# ---- numbers ----

def ratio(rows, base, arm, inp, key="wall"):
    """Median of base/arm over the rounds, paired, with a 95% interval from resampled rounds."""
    by = {}
    for r in rows:
        if r["input"] == inp and not r["code"] and value(r, key) is not None: by.setdefault(r["round"], {})[r["arm"]] = value(r, key)
    q = [v[base] / v[arm] for v in by.values() if base in v and arm in v and v[arm]]
    if not q: return None
    rng = random.Random(0)
    m = sorted(st.median(rng.choices(q, k=len(q))) for _ in range(2000))
    return dict(mid=st.median(q), low=m[50], high=m[1949], n=len(q))


def verdict(r):
    if not r: return "no paired runs"
    if r["n"] < 5: return f"only {r['n']} rounds"
    if r["low"] > 1.02: return "faster"
    if r["high"] < 1 / 1.02: return "slower"
    return "no clear difference"


def value(r, key): return r.get(key) if key in r else r.get("own", {}).get(key)


TOTAL = "all together"


def totals(meta, rows):
    """For several inputs: one more row for each round and arm, the sum over the inputs. Only whole rounds count."""
    if len(meta["inputs"]) < 2: return []
    by = {}
    for r in rows:
        if not r["code"]: by.setdefault((r["round"], r["arm"]), []).append(r)
    return [dict(round=n, arm=x, input=TOTAL, code=0, wall=sum(r["wall"] for r in v), **({"cpu": sum(r["cpu"] for r in v)} if all("cpu" in r for r in v) else {}),
                 **({"peak_mb": max(r["peak_mb"] for r in v)} if all("peak_mb" in r for r in v) else {}), **({"other": round(st.mean(r["other"] for r in v), 2)} if all("other" in r for r in v) else {}))
            for (n, x), v in by.items() if len(v) == len(meta["inputs"])]


def summary(meta, rows):
    """One dict for each input and arm. The report and the printed table both read this."""
    out, base, extra = [], meta["arms"][0]["name"], totals(meta, rows)
    rows = rows + extra
    for i in ([dict(name=TOTAL)] if extra else []) + meta["inputs"]:
        for a in meta["arms"]:
            rs = [r for r in rows if r["input"] == i["name"] and r["arm"] == a["name"]]
            ok = [r for r in rs if not r["code"]]
            if not rs: continue
            d = dict(input=i["name"], arm=a["name"], runs=len(ok), failed=len(rs) - len(ok))
            for k in ["wall", "cpu", "peak_mb", "other", *sorted({k for r in ok for k in r.get("own", {})})]:
                v = [value(r, k) for r in ok if value(r, k) is not None]
                if v: d[k] = dict(mid=st.median(v), low=min(v), high=max(v))
            if a["name"] != base:
                d["speedup"] = ratio(rows, base, a["name"], i["name"], meta.get("metric", "wall"))
                wrong = any(c["arm"] == a["name"] and i["name"] in (c["input"], TOTAL) and not c["ok"] for c in meta.get("same", []))
                d["verdict"] = "OUTPUT NOT THE SAME" if wrong else verdict(d["speedup"])
            out.append(d)
    return out


def table(meta, rows):
    f = lambda d, k, n=2: f"{d[k]['mid']:.{n}f} ({d[k]['low']:.{n}f}-{d[k]['high']:.{n}f})" if k in d else "-"
    lines = [f"{'input':14}{'arm':14}{'elapsed s':24}{'CPU s':24}{'peak MB':10}{'other cores':13}against {meta['arms'][0]['name']}"]
    ds, few = summary(meta, rows), None
    if len(meta["inputs"]) > 8:  # the total, and the inputs that changed the most
        few = set(sorted((d["input"] for d in ds if "speedup" in d and d["speedup"] and d["input"] != TOTAL), key=lambda n: -max(abs(math.log(d["speedup"]["mid"])) for d in ds if d["input"] == n and d.get("speedup")))[:8]) | {TOTAL}
    for d in ds:
        if few and d["input"] not in few: continue
        s = d.get("speedup")
        lines.append(f"{d['input'][:13]:14}{d['arm'][:13]:14}{f(d, 'wall', 3 if d.get('wall', {}).get('mid', 1) < 1 else 2):24}{f(d, 'cpu'):24}{d['peak_mb']['mid'] if 'peak_mb' in d else 0:<10.0f}{d['other']['mid'] if 'other' in d else 0:<13.1f}"
                     + (f"{s['mid']:.2f}x ({s['low']:.2f}-{s['high']:.2f}) {d['verdict']}" if s else "") + (f"  {d['failed']} FAILED" if d["failed"] else ""))
        own = [k for k in d if k not in ("input", "arm", "runs", "failed", "wall", "cpu", "peak_mb", "other", "speedup", "verdict")]
        if own: lines.append(" " * 28 + "  ".join(f"{k} {d[k]['mid']:.4g}" for k in own))
    if few: lines.append(f"The total, and the 8 of {len(meta['inputs'])} inputs that changed the most. The report has all of them.")
    same = meta.get("same", [])
    busy = [r["other"] for r in rows if "other" in r]
    if busy and st.median(busy) > 2: lines.append(f"The Mac was busy: other programs used {st.median(busy):.1f} cores in the median run. Trust CPU seconds more than elapsed, or run it again later.")
    if few and all(c["ok"] for c in same): lines.append(f"output: the same on all {len(meta['inputs'])} inputs"); same = []
    for c in same: lines.append(f"output of {c['arm']} on {c['input']}: {c['say']}")
    return "\n".join(lines)


# ---- run ----

def quiet(limit, cores):
    """Wait, for at most `limit` seconds, until others use fewer than `cores` cores. Returns the seconds waited."""
    from measure import other_cores
    t = time.time()
    while time.time() - t < limit and other_cores() > cores: time.sleep(0.5)
    return time.time() - t


def digest(path, canon, seen={}):
    """(hash of the plain output, hash after --canon, the bytes after --canon). The filter runs once for each distinct output."""
    b = Path(path).read_bytes()
    if b"PERF " in b: b = b"\n".join(l for l in b.split(b"\n") if not l.startswith(b"PERF "))
    raw = hashlib.sha256(b).hexdigest()[:16]
    if not canon: return raw, raw, b
    if raw not in seen:
        p = subprocess.run(canon, shell=True, input=b, capture_output=True)
        if p.returncode: sys.exit(f"--canon failed: {p.stderr.decode()[-500:]}")
        seen[raw] = hashlib.sha256(p.stdout).hexdigest()[:16], p.stdout
    return raw, *seen[raw]


def own_numbers(path):
    d = {}
    for l in Path(path).read_bytes().split(b"\n"):
        if l.startswith(b"PERF "): d |= json.loads(l[5:])
    return d


def once(meta, arm, inp, tmp, env=None, cmd=None, **kw):
    from measure import run
    out = tmp / "out"
    out.unlink(missing_ok=True)
    c = command(cmd or arm["cmd"], inp["value"], out)
    if meta.get("before"): subprocess.run(command(meta["before"], inp["value"], out), shell=True, cwd=arm.get("cwd"), check=True, stdout=subprocess.DEVNULL)
    r = run(c, cwd=arm.get("cwd"), env=dict(os.environ, **(env or {})), stdout=str(tmp / "stdout"), **kw)
    if r["code"] == meta.get("exit", 0): r["code"] = 0
    elif not r["code"]: r["code"] = -1; print(f"exit code 0, but --exit {meta['exit']} was given", file=sys.stderr)
    if r["code"]: print(f"{arm['name']} on {inp['name']} exited with {r['code']}:\n{(tmp / 'stdout.err').read_text(errors='replace')[-1500:]}", file=sys.stderr)
    return r, out if "{out}" in arm["cmd"] else tmp / "stdout"


def cmd_run(a):
    folder = Path(a.folder); folder.mkdir(parents=True, exist_ok=True)
    if (folder / "runs.jsonl").exists() and (folder / "runs.jsonl").stat().st_size: sys.exit(f"{folder} already holds runs. Use a new folder for each comparison.")
    arms = [dict(name=k, cmd=v, cwd=str(Path(dict(map(pair, a.cwd)).get(k) or dict(map(pair, a.cwd)).get("all") or ".").expanduser().resolve())) for k, v in map(pair, a.arm)]
    inputs = [dict(name=k, value=v) for k, v in map(pair, a.input)] or [dict(name="all", value=None)]
    if a.inputs:
        files = sorted(glob.glob(os.path.expanduser(a.inputs), recursive=True))
        if not files: sys.exit(f"--inputs {a.inputs!r} matches no file")
        top = os.path.commonpath([os.path.dirname(os.path.abspath(f)) for f in files])
        inputs = [dict(name=os.path.relpath(os.path.abspath(f), top).replace("/", "__"), value=os.path.abspath(f)) for f in files]
    if (a.input or a.inputs) and not all("{input}" in x["cmd"] for x in arms): sys.exit("--input is set, but an arm's command does not use {input}")
    meta = dict(title=a.title or folder.name, question=a.question, arms=arms, inputs=inputs, rounds=a.rounds, warmup=a.warmup, before=a.before, canon=a.canon, exit=a.exit, metric=a.metric, stages=[pair(s) for s in a.stage],
                changes=a.steps, machine=machine(), date=time.strftime("%Y-%m-%d %H:%M"), same=[])
    save(folder, meta)
    held, waited = lock(fcntl.LOCK_EX), 0
    tmp, first, best, bad = Path(tempfile.mkdtemp(prefix="perf-lab-")), {}, {}, 0
    rows = []
    with open(folder / "runs.jsonl", "w") as f:
        for n in range(-a.warmup, a.rounds):
            jobs = [(x, i) for x in arms for i in inputs]
            random.Random(n).shuffle(jobs)
            for x, i in jobs:
                if waited < a.quiet: waited += quiet(min(20, a.quiet - waited), a.busy)
                r, out = once(meta, x, i, tmp, timeout=a.timeout)
                if n < 0:
                    if r["code"]: sys.exit("The warm-up run failed, so nothing was timed. If this exit code is normal for the command, add --exit CODE.")
                    continue
                curve = r.pop("curve")
                r = dict(round=n, arm=x["name"], input=i["name"], **r)
                if not r["code"]:
                    r["own"] = own_numbers(tmp / "stdout")
                    if not a.no_check:
                        r["raw"], r["hash"], b = digest(out, a.canon)
                        first.setdefault((x["name"], i["name"]), b)
                    best.setdefault((x["name"], i["name"]), []).append((r["wall"], n, curve))
                rows.append(r); f.write(json.dumps(r) + "\n"); f.flush()
            print(f"round {n + 1} of {a.rounds}" if n >= 0 else "warm-up", file=sys.stderr)
    del held
    (folder / "curves").mkdir(exist_ok=True)
    for (x, i), v in best.items():  # keep the curve of the median run
        v.sort(key=lambda z: z[0]); w, n, c = v[(len(v) - 1) // 2]
        (folder / "curves" / f"{x}@{i}.json").write_text(json.dumps(dict(round=n, wall=w, **c)))
    meta["waited"] = round(waited)
    if not a.no_check: meta["same"], bad = compare(meta, rows, first)
    save(folder, meta)
    print(table(meta, rows))
    if bad: sys.exit(3)


def compare(meta, rows, first):
    """Is every arm's output the base's output? Says where the first difference is."""
    res, bad, base = [], 0, meta["arms"][0]["name"]
    for i in meta["inputs"]:
        h = {a["name"]: {r["hash"] for r in rows if r["arm"] == a["name"] and r["input"] == i["name"] and "hash" in r} for a in meta["arms"]}
        for a in meta["arms"]:
            k = dict(arm=a["name"], input=i["name"], ok=False)
            if not h[a["name"]]: k["say"] = "no successful run"
            elif len(h[a["name"]]) > 1: k["say"] = "CHANGES from run to run. Give --canon a filter that removes what may differ"
            elif a["name"] == base:
                n = len(first[base, i["name"]])
                k |= dict(ok=n > 0, say=f"the same in every run, {n:,} bytes" if n else "EMPTY, so nothing was compared. Print the result, or write it to {out}")
            elif h[a["name"]] == h[base]: k |= dict(ok=True, say=f"same as {base}")
            else:
                p, q = first[base, i["name"]] if (base, i["name"]) in first else b"", first[a["name"], i["name"]]
                at = next((n for n, (c, d) in enumerate(zip(p, q)) if c != d), min(len(p), len(q)))
                k["say"] = f"DIFFERENT at byte {at:,}: {base} has {p[max(0, at - 30):at + 50]!r}, {a['name']} has {q[max(0, at - 30):at + 50]!r}"
            bad += not k["ok"]; res.append(k)
    return res, bad


def cmd_check(a):
    """One more run of each arm. Where its plain output is the one that the timed runs wrote, the answer covers those runs too."""
    folder, meta, rows = load(a.folder)
    tmp, first, new, loose = Path(tempfile.mkdtemp(prefix="perf-lab-")), {}, [], set()
    for i in meta["inputs"]:
        for x in meta["arms"]:
            r, out = once(meta, x, i, tmp)
            if r["code"]: sys.exit(1)
            raw, h, first[x["name"], i["name"]] = digest(out, a.canon)
            new.append(dict(arm=x["name"], input=i["name"], hash=h))
            timed = {r.get("raw", r.get("hash")) for r in rows if r["arm"] == x["name"] and r["input"] == i["name"] and not r["code"]}
            if timed != {raw}: loose.add((x["name"], i["name"]))
    meta["same"], bad = compare(meta, new, first)
    for c in meta["same"]:
        if c["ok"] and a.canon: c["say"] += f", after the filter `{a.canon}`"
        if c["ok"] and (c["arm"], c["input"]) in loose: c["say"] += " (one run checked: the timed runs wrote other bytes)"
    meta["canon"] = a.canon; save(folder, meta)
    print(table(meta, rows))
    if bad: sys.exit(3)


def cmd_show(a):
    _, meta, rows = load(a.folder)
    print(table(meta, rows))


def cmd_add(a):
    folder = Path(a.folder); folder.mkdir(parents=True, exist_ok=True)
    names = dict(map(pair, a.rename))
    rows, scale = [], {"wall": a.wall_scale, "cpu": a.cpu_scale}
    for l in open(a.runs):
        x = json.loads(l)
        if any(str(x.get(k)) != v for k, v in map(pair, a.where)): continue
        arm = str(x[a.arm_key]); r = dict(round=x.get(a.round_key, 0), arm=names.get(arm, arm), input=str(x[a.input_key]) if a.input_key else "all", code=x.get("code", 0))
        for k, src in dict(wall=a.wall_key, cpu=a.cpu_key, peak_mb=a.memory_key, load="load", procs="procs", other="other").items():
            if x.get(src) is not None: r[k] = x[src] * scale.get(k, 1)
        rows.append(r)
    if not rows: sys.exit("no row matched")
    if not a.round_key in json.loads(open(a.runs).readline()):  # number the runs of each arm in the order of the file
        c = {}
        for r in rows: k = r["arm"], r["input"]; r["round"] = c[k] = c.get(k, -1) + 1
    seen = lambda k: list(dict.fromkeys(r[k] for r in rows))
    order = [names.get(x, x) for x in a.order.split(",")] if a.order else seen("arm")
    old = json.loads((folder / "meta.json").read_text()) if (folder / "meta.json").exists() else {}
    meta = dict(title=a.title or old.get("title") or folder.name, question=a.question, arms=[dict(name=n, cmd=None) for n in order], inputs=[dict(name=n, value=None) for n in seen("input")], rounds=len(seen("round")),
                metric="wall", stages=[], changes=a.steps, machine=machine(), date=time.strftime("%Y-%m-%d %H:%M"), source=str(a.runs), same=[dict(arm=order[0], input="", ok=True, say=a.proof)] if a.proof else [])
    save(folder, meta)
    (folder / "runs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows if r["arm"] in order))
    print(table(meta, [r for r in rows if r["arm"] in order]))


def cmd_wait(a):
    held = lock(fcntl.LOCK_SH)
    sys.exit(subprocess.call(a.cmd[1:] if a.cmd[:1] == ["--"] else a.cmd))


def cmd_stacks(a):
    import stacks
    folder, meta, rows = load(a.folder)
    if a.stage: meta["stages"] = [pair(s) for s in a.stage]; save(folder, meta)
    if a.profile:
        x, i = a.arm or [meta["arms"][0]["name"]], a.input or [meta["inputs"][0]["name"]]
        if len(x) != 1 or len(i) != 1: sys.exit("--profile needs one --arm and one --input")
        return stacks.save_profile(folder, x[0], i[0], a.profile)
    held, tmp = lock(fcntl.LOCK_EX), Path(tempfile.mkdtemp(prefix="perf-lab-"))
    for i in meta["inputs"]:
        if a.input and i["name"] not in a.input: continue
        for x in meta["arms"]:
            if a.arm and x["name"] not in a.arm: continue
            walls = [r["wall"] for r in rows if r["arm"] == x["name"] and r["input"] == i["name"] and not r["code"]]
            stacks.capture(folder, meta, x, i, tmp, once, max(30, 10 * max(walls)) if walls else 600)


def cmd_report(a):
    import report
    folder, meta, rows = load(a.folder)
    if a.stage: meta["stages"] = [pair(s) for s in a.stage]; save(folder, meta)
    print(report.write(folder, meta, rows + totals(meta, rows), summary(meta, rows)))


def cmd_commits(a):
    import commits
    commits.main(a)


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = p.add_subparsers(dest="do", required=True)


def add(name, fn, *args):
    s = sub.add_parser(name); s.set_defaults(fn=fn)
    if name != "wait": s.add_argument("folder")
    for names, kw in args: s.add_argument(*names.split(), **kw)


L = dict(action="append", default=[])
add("run", cmd_run, ("--arm", L | dict(required=True, metavar="NAME=CMD")), ("--input", L | dict(metavar="NAME=VALUE")), ("--inputs", dict(metavar="GLOB")), ("--rounds", dict(type=int, default=10)), ("--warmup", dict(type=int, default=1)),
    ("--cwd", L | dict(metavar="ARM=FOLDER", help="where an arm runs; all=FOLDER sets every arm")), ("--before", dict(help="run before each timed run, not timed (clear a cache)")),
    ("--canon", dict(help="filter for the output before it is compared (stdin to stdout)")), ("--no-check", dict(action="store_true", help="do not compare outputs")),
    ("--metric", dict(default="wall", help="number that decides the verdict: wall, cpu, or one of your PERF numbers")), ("--stage", L | dict(metavar="NAME=REGEX")),
    ("--steps", dict(action="store_true", help="each arm adds one change to the arm before it: draws what each change gave")),
    ("--quiet", dict(type=int, default=120, help="seconds in all to wait for a quiet machine")), ("--busy", dict(type=float, default=2, help="cores that others may use")),
    ("--exit", dict(type=int, default=0, metavar="CODE", help="the exit code that means success (a checker that finds problems exits 1)")),
    ("--timeout", dict(type=int, default=600)), ("--title", {}), ("--question", {}))
add("check", cmd_check, ("--canon", {}))
add("show", cmd_show)
add("stacks", cmd_stacks, ("--arm", L), ("--input", L), ("--stage", L | dict(metavar="NAME=REGEX", help="groups stacks into stages; the first match wins")), ("--profile", dict(metavar="FILE", help="use a .cpuprofile or a Chrome trace that you already have, in place of a new recording")))
add("report", cmd_report, ("--stage", L | dict(metavar="NAME=REGEX", help="group the recorded stacks again")))
add("commits", cmd_commits, ("--repo", dict(required=True)), ("--range", dict(required=True)), ("--cmd", dict(required=True)), ("--build", {}), ("--find", dict(action="store_true")), ("--path", L), ("--rounds", dict(type=int, default=5)),
    ("--most", dict(type=int, default=12, help="commits to time, spread evenly over the range")), ("--metric", dict(default="wall")), ("--title", {}))
add("add", cmd_add, ("--runs", dict(required=True)), ("--arm-key", dict(default="arm")), ("--input-key", {}), ("--round-key", dict(default="round")), ("--wall-key", dict(default="wall")), ("--cpu-key", dict(default="cpu")), ("--memory-key", dict(default="rss_mb")),
    ("--wall-scale", dict(type=float, default=1)), ("--cpu-scale", dict(type=float, default=1)), ("--where", L), ("--order", dict(help="arms to keep, base first, comma separated")), ("--rename", L), ("--steps", dict(action="store_true")), ("--proof", dict(help="how the same output was proved")), ("--title", {}), ("--question", {}))
add("wait", cmd_wait, ("cmd", dict(nargs=argparse.REMAINDER)))
if __name__ == "__main__":
    a = p.parse_args(); a.fn(a)
