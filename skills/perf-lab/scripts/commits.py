"""Times one command at many commits, and says which commit changed the time. Works in a clone, so your checkout and its
worktree list stay as they are. Built commits stay in ~/.cache/perf-lab/commits for the next call."""
import fcntl, json, random, re, statistics as st, subprocess, sys, tempfile, time
from pathlib import Path


def git(repo, *a): return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True).stdout.strip()


def main(a):
    from perf import lock, machine, once, own_numbers, save, table, value
    folder, repo = Path(a.folder), Path(git(Path(a.repo).expanduser(), "rev-parse", "--show-toplevel"))
    if (folder / "runs.jsonl").exists(): sys.exit(f"{folder} already holds runs. Use a new folder.")
    first, _, last = a.range.partition("..")
    if not last: sys.exit("--range needs A..B")
    shas = [git(repo, "rev-parse", first + "^{commit}")] + git(repo, "rev-list", "--reverse", "--first-parent", f"{first}..{last}", *(["--", *a.path] if a.path else [])).split()
    if len(shas) < 2: sys.exit("the range holds no commit")
    subject = {s: git(repo, "log", "-1", "--format=%s", s) for s in shas}
    clone = Path.home() / ".cache/perf-lab/commits" / repo.name
    if not (clone / "main").exists(): subprocess.run(["git", "clone", "-q", "--no-checkout", str(repo), str(clone / "main")], check=True)
    git(clone / "main", "fetch", "-q", str(repo), shas[0], shas[-1])
    folder.mkdir(parents=True, exist_ok=True)
    tmp, rows, skip, rounds = Path(tempfile.mkdtemp(prefix="perf-lab-")), [], set(), 0
    name = lambda s: f"{s[:7]} {subject[s][:48]}"
    log = open(folder / "runs.jsonl", "w")

    def ready(s):
        d = clone / s[:12]
        if s in skip: return False
        if not (clone / (s[:12] + ".ok")).exists():
            if not d.exists(): git(clone / "main", "worktree", "add", "--detach", str(d), s)
            if a.build:
                held = lock(fcntl.LOCK_SH); r = subprocess.run(a.build, shell=True, cwd=d, capture_output=True, text=True); del held
                if r.returncode: print(f"skip {name(s)}: the build failed\n{(r.stdout + r.stderr)[-400:]}", file=sys.stderr); skip.add(s); return False
            (clone / (s[:12] + ".ok")).touch()
        return True

    def measure(todo):
        nonlocal rounds
        todo = [s for s in todo if ready(s)]
        held = lock(fcntl.LOCK_EX)
        for n in range(-1, a.rounds):
            random.Random(n).shuffle(todo)
            for s in todo:
                r, _ = once({}, dict(name=name(s), cmd=a.cmd, cwd=str(clone / s[:12])), dict(name="all", value=None), tmp)
                if r["code"]: skip.add(s); continue
                if n < 0: continue
                r.pop("curve"); r = dict(round=rounds + n, arm=name(s), input="all", own=own_numbers(tmp / "stdout"), **r)
                rows.append(r); log.write(json.dumps(r) + "\n"); log.flush()
            todo = [s for s in todo if s not in skip]
        rounds += a.rounds; del held
        return {s: [value(r, a.metric) for r in rows if r["arm"] == name(s)] for s in todo}

    if a.find:
        lo, hi, steps = 0, len(shas) - 1, 0
        ends = measure([shas[0], shas[-1]])
        if len(ends) < 2: sys.exit("an end of the range does not run")
        p, q = ends[shas[0]], ends[shas[-1]]
        if min(max(p), max(q)) >= max(min(p), min(q)): print("the two ends overlap: there may be no change to find. Try more --rounds", file=sys.stderr)
        while hi - lo > 1:
            mid = next((m for m in sorted(range(lo + 1, hi), key=lambda m: abs(m - (lo + hi) / 2)) if ready(shas[m])), None)
            if mid is None: break
            v = measure([shas[lo], shas[mid], shas[hi]])  # all three again, so that drift in the machine cannot decide
            if len(v) < 3: continue
            x, y, z = (st.median(v[shas[k]]) for k in (lo, mid, hi))
            print(f"{hi - lo} commits left: {x:.3f} | {name(shas[mid])} {y:.3f} | {z:.3f}", file=sys.stderr)
            lo, hi = (lo, mid) if abs(y - x) > abs(z - y) else (mid, hi)
        print(f"largest step: {name(shas[hi])}" + (f"  ({hi - lo - 1} commits before it could not be timed)" if hi - lo > 1 else ""))
    else:
        k = min(a.most, len(shas)); pick = sorted({round(i * (len(shas) - 1) / (k - 1)) for i in range(k)})
        if len(pick) < len(shas): print(f"timing {len(pick)} of {len(shas)} commits; raise --most for all of them", file=sys.stderr)
        measure([shas[i] for i in pick])
    seen = {r["arm"] for r in rows}
    meta = dict(title=a.title or f"{repo.name}: {a.range}", question=None, arms=[dict(name=name(s), cmd=a.cmd) for s in shas if name(s) in seen], inputs=[dict(name="all", value=None)], rounds=rounds, warmup=1, metric=a.metric,
                stages=[], changes=True, machine=machine(), date=time.strftime("%Y-%m-%d %H:%M"), same=[])
    save(folder, meta); print(table(meta, rows))
