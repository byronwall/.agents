"""Records CPU stacks of every process a command starts, and saves them as one small JSON file for each arm and input.

Python, native programs and their children: stacksampler.c, loaded into each process. Node: --cpu-prof, which names
JavaScript functions; the sampler then only supplies the CPU that V8 spends outside JavaScript. Chrome: a .cpuprofile
or a trace that browser.mjs or DevTools saved, through import_profile."""
import bisect, collections, json, os, re, shlex, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def sampler():
    src, lib = HERE / "stacksampler.c", Path.home() / ".cache/perf-lab/libstacks.dylib"
    if not lib.exists() or lib.stat().st_mtime < src.stat().st_mtime:
        lib.parent.mkdir(parents=True, exist_ok=True)
        new = lib.with_suffix(f".{os.getpid()}")  # another session may have the old file loaded
        subprocess.run(["cc", "-O2", "-dynamiclib", "-o", str(new), str(src)], check=True); new.replace(lib)
    return lib


class Frames:
    """Names each frame once. kind: own (your code), lib (a dependency), sys (the language runtime and macOS)."""
    def __init__(self, *roots): self.ids, self.list, self.roots = {}, [], sorted(map(str, roots), key=len, reverse=True)

    def id(self, name, file, line, kind):
        k = (name, file, line)
        if k not in self.ids: self.ids[k] = len(self.list); self.list.append([name, file, line, kind])
        return self.ids[k]

    def source(self, name, file, line):
        kind = "lib" if re.search(r"site-packages|node_modules|dist-packages|chrome-extension:", file) else "sys" if re.search(r"/lib/python3|^<|^node:|^$|^/usr/|^/System/", file) else "own"
        short = re.sub(r"^https?://[^/]+/|^file://", "", file)
        if name == "(program)": name = "outside JavaScript (layout, paint, native code)"
        short = next((short[len(r):] for r in self.roots if short.startswith(r)), short).lstrip("/")
        short = re.sub(r".*/(site-packages|node_modules(?:/\.pnpm/[^/]+/node_modules)?|lib/python3\.\d+)/", "", short)
        return self.id(name, short, line, kind)


def name_addresses(images, wanted):
    """{address: (function, image path)} through atos. macOS's own libraries keep only their library name: atos reads them
    wrongly outside the shared cache, and a wrong name is worse than none."""
    bases, by, out, jobs = sorted(images), collections.defaultdict(list), {}, []
    for a in wanted:
        k = bisect.bisect_right(bases, a) - 1
        if k >= 0: by[images[bases[k]], bases[k]].append(a)
    for (path, base), addrs in by.items():
        if path.startswith(("/usr/lib/", "/System/")): out.update((a, ("", path)) for a in addrs); continue
        for n in range(0, len(addrs), 2000):
            part = addrs[n:n + 2000]
            jobs.append((path, part, subprocess.Popen(["atos", "-o", path, "-l", hex(base), *map(hex, part)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)))
    for path, part, p in jobs:
        lines = p.communicate()[0].splitlines()
        for a, l in zip(part, lines if len(lines) == len(part) else [""] * len(part)):
            m = re.match(r"(.+?) \(in ", l)
            out[a] = (re.sub(r"\.llvm\.\d+$|\.cold(\.\d+)?$", "", m[1]) if m else "?", path)
    return out


SYSTEM = dict(libsystem_kernel="system calls", libsystem_malloc="memory allocation", libsystem_platform="memory copy", libsystem_pthread="threads", dyld="load libraries", libdyld="thread-local data")
EVAL = re.compile(r"_PyEval_EvalFrameDefault|_TAIL_CALL_")


def join(addresses, names, segs, codes, frames, main):
    """One stack, root first, from the native frames and CPython's own frames. Each run of the interpreter loop on the
    native side is replaced by the Python functions it was running. The rest of libpython is plumbing: only the innermost
    function is kept, to say what the interpreter was doing."""
    stack, k, inside, last = [], 0, False, None

    def push(i):
        if not stack or stack[-1] != i: stack.append(i)

    def python(seg):
        for c in seg:
            f = codes.get(c)
            if f is None: continue
            push(frames.id("import", "", 0, "sys") if "importlib" in frames.list[f][1] else f)
    for (fn, path), maybe in ((names.get(x, ("?", "")), m) for x, m in reversed(addresses)):
        lib = Path(path).name
        if EVAL.match(fn):
            if not inside and k < len(segs): python(segs[k]); k += 1
            inside, last = True, None
            continue
        if maybe and fn == "?": continue
        inside = False
        if "gc_collect" in fn: push(frames.id("garbage collection", lib, 0, "sys")); last = None
        elif re.match(r"(lib)?[Pp]ython", lib): last = (fn, "python") if segs else None
        elif path.startswith(("/usr/lib/", "/System/")): last = (SYSTEM.get(lib.split(".")[0], lib), lib)
        elif fn not in ("start", "_start", "DYLD-STUB"):
            push(frames.id(fn, lib, 0, "sys" if lib in ("node", "deno", "bun") else "own" if path == main else "lib")); last = None
    for s in segs[k:]: python(s)
    if last: push(frames.id(*last, 0, "sys"))
    return stack or [frames.id("start and exit", "", 0, "sys")]


def native_pid(text, frames, exe_root):
    """Yields (process info, samples) from one sampler file. A sample is (time ns, thread, cpu us, frame ids root first)."""
    images, codes, raw, info = {}, {}, [], None
    for l in text.split("\n"):
        c = l[:1]
        if c == "S":
            _, t, tid, cpu, _, rest = l.split(" ", 5)
            if cpu != "0": raw.append((int(t), int(tid), int(cpu), rest))
        elif c == "P":
            _, t, pid, ppid, prog = l.split(" ", 4)
            info = dict(pid=int(pid), ppid=int(ppid), name=prog, start=(info or {}).get("start", int(t)))
            images, codes = {}, {}
        elif c == "I": _, a, path = l.split(" ", 2); images[int(a, 16)] = path
        elif c == "C":
            _, i, line, rest = l.split(" ", 3); n, _, f = rest.partition("\t")
            codes[i] = frames.source(n, f, int(line))
    pcs = collections.defaultdict(set); split = []
    for t, tid, cpu, rest in raw:
        nat, _, py = rest.partition("|")
        a = []
        for k, x in enumerate(nat.split(",")):
            v = int(x, 16); maybe = v >> 63; v &= (1 << 63) - 1
            a.append((v if k == 0 else v - 1, maybe))
        split.append((t, tid, cpu, a, py.split(",") if py else []))
    names = name_addresses(images, {x for s in split for x, _ in s[3]})
    main = next(iter(sorted(images.items(), key=lambda kv: Path(kv[1]).name != Path(info["name"]).name)), (0, ""))[1] if images else ""
    out = []
    for t, tid, cpu, a, py in split:
        segs, seg = [], []
        for x in py:  # leaf first; "-" is where C code called Python
            if x == "-": segs.append(seg); seg = []
            else: seg.append(x)
        if seg: segs.append(seg)
        segs = [s[::-1] for s in segs[::-1] if s]  # root first
        out.append((t, tid, cpu, tuple(join(a, names, segs, codes, frames, main)[:200])))
    return info, out


WAITS = {"(idle)", "spawnSync", "execFileSync", "execSync"}


def cpuprofile(prof, frames):
    """Samples of a V8 .cpuprofile: (time us, cpu us, frame ids root first). Waiting is left out."""
    nodes = {n["id"]: n for n in prof["nodes"]}
    up = {c: n["id"] for n in prof["nodes"] for c in n.get("children", [])}
    up |= {n["id"]: n["parent"] for n in prof["nodes"] if "parent" in n}
    memo = {}

    def stack(i):
        if i not in memo:
            c = nodes[i]["callFrame"]; fn = c["functionName"] or "(anonymous)"
            base = stack(up[i]) if i in up else ()
            memo[i] = base if fn == "(root)" else None if fn in WAITS or base is None else base + (frames.source(fn, c["url"], c["lineNumber"] + 1),)
        return memo[i]
    t, out = prof["startTime"], []
    for i, d in zip(prof["samples"], prof["timeDeltas"]):
        t += d; s = stack(i)
        if s is not None and d > 0: out.append((t, d, s))
    return out


def pack(frames, procs):
    """procs: [(info, [(t seconds from the start, cpu ms, thread, stack)])]"""
    ids, table, rows = {}, [], []
    for n, (info, samples) in enumerate(procs):
        for t, w, tid, s in samples:
            if s not in ids: ids[s] = len(table); table.append(s)
            rows.append([n, round(t, 4), round(w, 3), ids[s], tid])
    return dict(frames=frames.list, procs=[i for i, _ in procs], stacks=table, samples=rows)


def import_profile(path, root="/"):
    """A .cpuprofile, or a Chrome trace that holds CPU profile events, as packed stacks."""
    d = json.loads(Path(path).read_text())
    frames = Frames(root)
    if "nodes" in d: profs = {"main": d}
    else:
        ev, profs = d["traceEvents"] if isinstance(d, dict) else d, {}
        label = {(e["pid"], e["tid"]): e["args"]["name"] for e in ev if e.get("name") == "thread_name"}
        for e in ev:
            if e.get("name") == "Profile": profs[e["pid"], e["id"]] = dict(startTime=e["args"]["data"]["startTime"], nodes=[], samples=[], timeDeltas=[], who=label.get((e["pid"], e["tid"]), "thread"))
        for e in ev:
            if e.get("name") != "ProfileChunk" or (e["pid"], e["id"]) not in profs: continue
            q, c = profs[e["pid"], e["id"]], e["args"]["data"]
            q["nodes"] += c.get("cpuProfile", {}).get("nodes", []); q["samples"] += c.get("cpuProfile", {}).get("samples", []); q["timeDeltas"] += c.get("timeDeltas", [])
    if not profs: sys.exit(f"{path} has no CPU profile. Record it with the JavaScript sampler on")
    got = [(p.get("who", "main"), cpuprofile(p, frames)) for p in profs.values()]
    t0 = min(s[0][0] for _, s in got if s)
    return pack(frames, [(dict(pid=n, name=who), [((t - t0) / 1e6, w / 1000, 0, s) for t, w, s in ss]) for n, (who, ss) in enumerate(got) if ss])


def save_profile(folder, arm, inp, path):
    d = import_profile(path)
    cpu, end = sum(s[2] for s in d["samples"]) / 1000, max(s[1] for s in d["samples"])
    d |= dict(wall=end, cpu=cpu, covered=1, page=True)
    (folder / "stacks").mkdir(exist_ok=True)
    (folder / "stacks" / f"{arm}@{inp}.json").write_text(json.dumps(d, separators=(",", ":")))
    print(f"{arm} on {inp}: {len(d['samples']):,} samples in {len(d['procs'])} threads, {cpu:.2f} s of work over {end:.2f} s")


def roots(meta, arm):
    """The folders of this arm: where it runs, and each path in its command that the other arms do not have. Without
    them, one function in two checkouts would look like two functions."""
    words = lambda a: {os.path.realpath(os.path.expanduser(w)) for w in shlex.split(a["cmd"]) if os.path.exists(os.path.expanduser(w))}
    other = set().union(*(words(a) for a in meta["arms"] if a["name"] != arm["name"]))
    return [arm.get("cwd") or "/", *(w if os.path.isdir(w) else os.path.dirname(w) for w in words(arm) - other)]


def outside(js, native, frames, step=0.02):
    """CPU of a Node process that is not JavaScript, at the time it was used: all of the helper threads, and the part of
    the main thread's CPU in each step that its JavaScript samples do not cover."""
    if not native: return []
    main, rest = native[0][2], collections.Counter()
    for t, w, tid in native:
        if tid == main: rest[int(t / step)] += w
    for t, w, *_ in js:  # a sample stands for the time before it
        while w > 0:
            b = int(t / step); part = min(w, max((t - b * step) * 1000, 0.01)); rest[b] -= part; w -= part; t -= part / 1000
    own, helper = ((frames.id(n, "", 0, "sys"),) for n in ("(node: start, compile, native code)", "(node helper threads: compile, GC)"))
    order = sorted(rest); left = 0.0; out = []
    for b in order:  # sampling jitter: a step with too much JavaScript borrows from the next one
        left += rest[b]
        if left > 0.05: out.append(((b + 1) * step, left, 0, own)); left = 0.0
    return out + [(t, w, tid, helper) for t, w, tid in native if tid != main]


def capture(folder, meta, arm, inp, tmp, once, limit):
    raw = tmp / "raw"
    exports = f"export STACKS_OUT={raw} DYLD_INSERT_LIBRARIES={sampler()} NODE_OPTIONS=\"$NODE_OPTIONS --cpu-prof --cpu-prof-interval=500 --cpu-prof-dir={raw}\"; "
    for n in range(3):  # Node's own profiler can hang on a lock in OpenSSL, about once in 100 recordings
        shutil.rmtree(raw, ignore_errors=True); raw.mkdir()
        r, _ = once(meta, arm, inp, tmp, cmd=exports + arm["cmd"], timeout=limit)
        if not r["code"]: break
        print(f"{arm['name']} failed while it was recorded, try {n + 1} of 3 (limit {limit:.0f} s)", file=sys.stderr)
    else: sys.exit(1)
    frames, native, js = Frames(*roots(meta, arm)), {}, collections.defaultdict(list)
    for f in raw.glob("*.txt"):
        info, s = native_pid(f.read_text(errors="replace"), frames, arm.get("cwd"))
        if info: native[info["pid"]] = (info, s)
    for f in raw.glob("*.cpuprofile"):
        js[int(f.name.split(".")[3])].append(cpuprofile(json.loads(f.read_text()), frames))
    page = {p: v for p, v in js.items() if p >= 900000}  # from browser.mjs: keep the page, not the script that drives it
    if page: js, native = page, {}
    if not native and not js: sys.exit(f"{arm['name']}: no stacks. Programs that Apple signs (/bin/sh, /usr/bin/python3) refuse the sampler; name the real program in the command")
    t0 = min([i["start"] / 1e9 for i, _ in native.values()] + [s[0][0] / 1e6 for v in js.values() for s in v if s])
    procs = []
    for pid, (info, s) in native.items():
        if pid in js:
            rows = [(t / 1e6 - t0, w / 1000, 0, st) for v in js.pop(pid) for t, w, st in v]
            procs.append((info, rows + outside(rows, [(t / 1e9 - t0, c / 1000, tid) for t, tid, c, _ in s], frames)))
        else: procs.append((info, [(t / 1e9 - t0, c / 1000, tid, st) for t, tid, c, st in s]))
    procs += [(dict(pid=pid, name="page" if page else "node"), [(t / 1e6 - t0, w / 1000, 0, st) for v in ps for t, w, st in v]) for pid, ps in js.items()]
    for info, _ in procs: info.pop("start", None)
    procs.sort(key=lambda p: p[1][0][0] if p[1] else 0)
    d = pack(frames, [p for p in procs if p[1]])
    got = sum(s[2] for s in d["samples"]) / 1000
    d |= dict(wall=r["wall"], cpu=r["cpu"], covered=got / r["cpu"])
    d["page"] = bool(page)
    (folder / "stacks").mkdir(exist_ok=True)
    (folder / "stacks" / f"{arm['name']}@{inp['name']}.json").write_text(json.dumps(d, separators=(",", ":")))
    print(f"{arm['name']} on {inp['name']}: {len(d['samples']):,} samples, " + (f"{got * 1000:.0f} ms of the page's main thread" if page else f"{len(d['procs'])} processes, {got:.2f} s of the {r['cpu']:.2f} s of CPU ({got / r['cpu']:.0%})") + f". Elapsed {r['wall']:.2f} s with the sampler on")


def tree(d):
    """Nested [frame id, cpu ms, children] with every process merged: the flame graph."""
    top = {}
    for _, _, w, s, _ in d["samples"]:
        level = top
        for f in d["stacks"][s]:
            n = level.setdefault(f, [0.0, {}]); n[0] += w; level = n[1]
    return top
