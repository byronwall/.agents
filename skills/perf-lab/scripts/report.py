"""Turns a run folder into report.html. All arithmetic is here; page.html only draws."""
import collections, json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
KINDS = [("your code", "own"), ("libraries", "lib"), ("runtime and system", "sys")]
KEEP = {"import", "garbage collection"}


def clean(name):
    """Drops the hashes that compilers add to a function's name. An address alone is a function without a name."""
    return re.sub(r"_[0-9a-f]{20,}|\$[0-9a-f]{32}$|::h[0-9a-f]{16}$", "", name) if not re.fullmatch(r"0x[0-9a-f]+", name) else "(no name)"


def shorten(stack, frames):
    """Drops runtime frames above your own code (thread start, pool loops, interpreter plumbing), and folds a function
    that calls itself. A stack with no code of yours keeps all its frames."""
    kinds = [frames[f][3] for f in stack]
    last = max((i for i, k in enumerate(kinds) if k != "sys"), default=-1)
    out = []
    for i, f in enumerate(stack):
        if last >= 0 and i < last and kinds[i] == "sys" and frames[f][0] not in KEEP: continue
        if not out or out[-1] != f: out.append(f)
    return out


def stage_of(stages, frames):
    """A function: stack -> index of its stage. The first stage whose pattern is anywhere in the stack wins."""
    if not stages: return lambda s: [k for _, k in KINDS].index(frames[s[-1]][3])
    pats, memo = [re.compile(p) for _, p in stages], {}

    def hit(f):
        if f not in memo: memo[f] = next((i for i, p in enumerate(pats) if p.search(f"{frames[f][0]} {frames[f][1]}")), len(pats))
        return memo[f]
    return lambda s: min(hit(f) for f in s)


def flame(d, stages, floor):
    """Flat rows [name, file, line, kind, depth, start ms, ms, self ms, stage] in drawing order."""
    fr, stage = d["frames"], stage_of(stages, d["frames"])
    short, st = [shorten(s, fr) for s in d["stacks"]], [stage(s) for s in d["stacks"]]
    root = [0.0, 0.0, collections.Counter(), {}]
    for _, _, w, s, _ in d["samples"]:
        n = root; n[0] += w
        for f in short[s]: n = n[3].setdefault(tuple(fr[f]), [0.0, 0.0, collections.Counter(), {}]); n[0] += w; n[2][st[s]] += w
        n[1] += w
    rows = []

    def walk(n, depth, x):
        for k, c in sorted(n[3].items(), key=lambda kv: -kv[1][0]):
            if c[0] >= floor: rows.append([*k, depth, round(x, 2), round(c[0], 2), round(c[1], 2), c[2].most_common(1)[0][0] if stages else [x for _, x in KINDS].index(k[3])]); walk(c, depth + 1, x)
            x += c[0]
    walk(root, 0, 0)
    return rows, root[0]


def functions(d):
    """{(name, file): [total ms, self ms]}; a function counts once in a stack."""
    out, fr = collections.defaultdict(lambda: [0.0, 0.0]), d["frames"]
    for _, _, w, s, _ in d["samples"]:
        st = d["stacks"][s]
        for k in {(fr[f][0], fr[f][1]) for f in st}: out[k][0] += w
        out[fr[st[-1]][0], fr[st[-1]][1]][1] += w
    return out


def lanes(d, stages, span, bins=500, most=20):
    """Busy time of each process or thread in time bins: [{name, cells: [[bin, stage, share of the bin]]}]"""
    stage = stage_of(stages, d["frames"]); st = [stage(s) for s in d["stacks"]]
    w = span / bins; by = collections.defaultdict(collections.Counter)
    threads = collections.defaultdict(set)
    for p, _, _, _, tid in d["samples"]: threads[p].add(tid)
    for p, t, ms, s, tid in d["samples"]:
        lane, left, b = (p, tid), ms / 1000, min(int(t / w), bins - 1)
        while left > 1e-9 and b >= 0:  # a sample stands for the time before it
            take = min(left, w); by[lane][b, st[s]] += take; left -= take; b -= 1
    tot = {k: sum(v.values()) for k, v in by.items()}
    keep = sorted((k for k in sorted(by, key=lambda k: -tot[k])[:most] if tot[k] > sum(tot.values()) / 200), key=lambda k: min(b for b, _ in by[k]))
    seen, out = collections.Counter(), []
    for p, tid in keep:
        i = d["procs"][p]; seen[p] += 1
        out.append(dict(name=i["name"] + (f" thread {seen[p]}" if len(threads[p]) > 1 else ""), pid=i["pid"], cpu=round(tot[p, tid], 3), cells=[[b, s, round(min(v / w, 1), 2)] for (b, s), v in sorted(by[p, tid].items()) if v / w > 0.02]))
    return dict(lanes=out, hidden=len(by) - len(keep), hidden_cpu=round(sum(tot[k] for k in by if k not in set(keep)), 3))


def curve_lanes(c, span, bins=500, most=20):
    """The same from CPU counters, when no stacks were recorded: no stages, one colour."""
    w, out = span / bins, []
    for pid, v in c["pids"].items():
        cells = collections.Counter(); t = c["t"][v["i"]:]
        for k in range(1, len(v["cpu"])):
            a, b, x = t[k - 1], t[k], v["cpu"][k] - v["cpu"][k - 1]
            for q in range(int(a / w), min(int(b / w), bins - 1) + 1): cells[q] += x * max(0, min(b, (q + 1) * w) - max(a, q * w)) / (b - a)
        out.append(dict(name="process", pid=pid, cpu=round(v["cpu"][-1], 3), cells=[[q, 0, round(x / w, 2)] for q, x in sorted(cells.items()) if x / w > 0.02], first=t[0]))
    keep = sorted(sorted(out, key=lambda x: -x["cpu"])[:most], key=lambda x: x["first"])
    return dict(lanes=keep, hidden=len(out) - len(keep), hidden_cpu=round(sum(x["cpu"] for x in out if x not in keep), 3))


def memory(c, points=400):
    total = [0.0] * len(c["t"])
    for v in c["pids"].values():
        for k, mb in enumerate(v["mb"]): total[min(v["i"] + k, len(total) - 1)] += mb
    step = max(1, len(total) // points)
    return [[c["t"][i], round(max(total[i:i + step]), 1)] for i in range(0, len(total), step)]


def write(folder, meta, rows, summary):
    names, stages = [a["name"] for a in meta["arms"]], meta.get("stages") or []
    data = dict(meta=meta, summary=summary, rows=[{k: v for k, v in r.items() if k in ("round", "arm", "input", "wall", "cpu", "peak_mb", "other", "load", "code", "own")} for r in rows],
                stages=[n for n, _ in stages] + ["everything else"] if stages else [n for n, _ in KINDS], staged=bool(stages), inputs={})
    for i in meta["inputs"]:
        read = lambda kind: {n: json.loads(p.read_text()) for n in names if (p := folder / kind / f"{n}@{i['name']}.json").exists()}
        st, cu, one = read("stacks"), read("curves"), {}
        for d in st.values():
            for f in d["frames"]: f[0] = clean(f[0])
        if st:
            totals = {n: sum(s[2] for s in d["samples"]) for n, d in st.items()}
            floor = max(totals.values()) / 1500
            fl = {n: flame(d, stages, floor) for n, d in st.items()}
            one["flame"] = {n: dict(rows=r, total=round(t, 1), page=st[n].get("page", False)) for n, (r, t) in fl.items()}
            fn = {n: functions(d) for n, d in st.items()}
            keys = {k for f in fn.values() for k, v in f.items() if v[1] >= floor * 3 or v[0] >= floor * 15}
            one["functions"] = [[k[0], k[1], {n: [round(x, 1) for x in f[k]] for n, f in fn.items() if k in f}] for k in keys]
            by = {}
            for n, d in st.items():
                g = stage_of(stages, d["frames"]); ss = [g(s) for s in d["stacks"]]; c = collections.Counter()
                for _, _, w, s, _ in d["samples"]: c[ss[s]] += w
                by[n] = [round(c[k], 1) for k in range(len(data["stages"]))]
            one["stage"] = by
            span = max(s[1] for d in st.values() for s in d["samples"])
            one["time"] = dict(span=span, bins=500, from_stacks=True, arms={n: lanes(d, stages, span) for n, d in st.items()})
        elif cu:
            span = max(c["wall"] for c in cu.values())
            one["time"] = dict(span=span, bins=500, from_stacks=False, arms={n: curve_lanes(c, span) for n, c in cu.items()})
        if cu: one["memory"] = {n: memory(c) for n, c in cu.items()}
        if one: data["inputs"][i["name"]] = one
    out = folder / "report.html"
    page = (HERE / "page.html").read_text()
    assert page.count("/*DATA*/null") == 1
    esc = meta["title"].replace("&", "&amp;").replace("<", "&lt;")
    out.write_text(page.replace("TITLE", esc, 1).replace("/*DATA*/null", json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")))
    return out
