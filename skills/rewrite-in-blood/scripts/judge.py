#!/usr/bin/env python3
"""The referee: same answer, then how fast. Every run is a fresh process, from its start to its last byte.

  judge.py self  CONFIG [ROUNDS]             the base lane against itself, with a new hash seed each time. Run this first.
  judge.py check CONFIG LANE [INPUT...]      LANE's bytes against base; the first difference; how often LANE fell back
  judge.py time  CONFIG ROUNDS OUT.jsonl LANE...   interleaved, one at a time; median (min-max); each lane
                                             against the first and the second one named. Wrap it in `gate.py time`.

CONFIG is JSON; its folder is the working folder of every command:
  {"inputs": {"small": "corpus/a.txt", "real": "corpus/b.txt", "hard": "corpus/hard"},
   "time":   ["real"],                       inputs to time; default all
   "lanes":  {"base": ["node", "bin/base.mjs", "{input}", "{out}"], "improved": [...], "blood": ["blood/lane", "{input}", "{out}"]},
   "canon":  "canon.py",                     optional: `canon(bytes) -> bytes`, for an order that base itself does not keep
   "env":    {"NAME": "value"},              optional, for every lane
   "timeout": 300}                           optional, seconds for one run
A lane writes its answer to {out}. Without {out} in its command, its stdout is the answer.

A lane that hands work to its fallback appends one line for each case to the file named by $JUDGE_FALLBACK_LOG.
Without that, a program that crashes and falls back still says SAME: only the time gives it away.

CPU and memory cover the whole process group, sampled every 5 ms on macOS: a fork server's workers are not our
children. A run under about 50 ms is too short to sample well: repeat the work inside one run (give
every lane a repeat count as an argument, and keep a second CONFIG for timing).
"""
import ctypes, importlib.util, json, os, random, resource, shutil, signal, statistics as st, subprocess, sys, tempfile, time

if sys.argv[1:2] == ["--run"]:  # a child of its own, so that rusage holds one run only
    limit, out, cmd = float(sys.argv[2]), sys.argv[3], sys.argv[4:]
    lib, buf, ids = None, (ctypes.c_uint64 * 64)(), (ctypes.c_int * 1024)()
    if sys.platform == "darwin":
        class Base(ctypes.Structure): _fields_ = [("n", ctypes.c_uint32), ("d", ctypes.c_uint32)]
        tb = Base(); ctypes.CDLL(None).mach_timebase_info(ctypes.byref(tb)); lib = ctypes.CDLL("/usr/lib/libproc.dylib")
    seen, peak, late = {}, 0, False
    stdout = subprocess.DEVNULL if out == "-" else open(out, "wb")
    a = time.perf_counter(); p = subprocess.Popen(cmd, process_group=0, stdout=stdout); wall = None
    while True:
        n = lib.proc_listpgrppids(p.pid, ids, ctypes.sizeof(ids)) if lib else 0
        mem = 0
        for pid in ids[:max(n, 0)]:
            if pid and lib.proc_pid_rusage(pid, 2, buf) == 0:
                seen[pid] = max(seen.get(pid, 0), buf[2] + buf[3]); mem += buf[9]
        peak = max(peak, mem)
        if wall is None and p.poll() is not None: wall = time.perf_counter() - a
        # Processes that outlive the program (a server it leaves behind) get one second.
        if wall is not None and (n <= 0 or not any(ids[:n]) or time.perf_counter() - a - wall > 1): break
        if wall is None and not late and time.perf_counter() - a > limit: late = True; os.killpg(p.pid, signal.SIGKILL)
        time.sleep(0.005 if lib else 0.001)
    u = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = sum(seen.values()) * tb.n / tb.d / 1e9 if lib else 0
    one = u.ru_maxrss * (1 if sys.platform == "darwin" else 1024)
    print(json.dumps(dict(code=p.returncode, late=late, wall=wall, cpu=max(cpu, u.ru_utime + u.ru_stime), peak_mb=max(peak, 0 if peak else one) / 1e6, procs=len(seen))))
    sys.exit()

if len(sys.argv) < 3 or sys.argv[1] not in ("self", "check", "time"):
    sys.exit(__doc__)
conf = json.load(open(sys.argv[2])); here = os.path.dirname(os.path.abspath(sys.argv[2]))
inputs, lanes = conf["inputs"], conf["lanes"]
canon = None
if conf.get("canon"):
    spec = importlib.util.spec_from_file_location("canon", os.path.join(here, conf["canon"]))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); canon = mod.canon
tmp = tempfile.mkdtemp(prefix="judge-")


def run(lane, name, keep=True, **env):
    """One run: its numbers, its answer (when `keep`), and its fallback lines."""
    out, log = f"{tmp}/out", f"{tmp}/fallback"
    for f in (out, log):
        if os.path.exists(f): os.remove(f)
    cmd = [x.replace("{input}", os.path.realpath(os.path.join(here, inputs[name]))).replace("{out}", out) for x in lanes[lane]]
    to_file = any("{out}" in x for x in lanes[lane])
    p = subprocess.run([sys.executable, os.path.abspath(__file__), "--run", str(conf.get("timeout", 300)), "-" if to_file else out, *cmd],
                       cwd=here, stdout=subprocess.PIPE, text=True, env={**os.environ, **conf.get("env", {}), "JUDGE_FALLBACK_LOG": log, **env})
    r = json.loads(p.stdout.strip().split("\n")[-1]) if p.stdout.strip() else sys.exit(f"{lane} on {name} did not start: {cmd}")
    if r["late"] or r["code"]: sys.exit(f"{lane} on {name}: " + ("over the time limit" if r["late"] else f"exit {r['code']}"))
    if not os.path.exists(out): sys.exit(f"{lane} on {name} wrote no answer to {{out}}")
    return r, open(out, "rb").read() if keep else None, open(log).read().splitlines() if os.path.exists(log) else []


def compare(x, y):
    """None when equal; else where they part. `canon` is tried only after the plain bytes differ."""
    if x == y: return "SAME", True
    if canon:
        x, y = canon(x), canon(y)
        if x == y: return "SAME after canon", True
    i = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y)))
    return f"DIFFERENT at byte {i}\n  base {x[max(0, i - 120):i + 80]}\n  lane {y[max(0, i - 120):i + 80]}", False


try:
    bad = 0
    if sys.argv[1] == "self":
        for name in inputs:
            first = run("base", name, PYTHONHASHSEED="1")[1]
            for k in range(2, int(sys.argv[3]) + 1 if len(sys.argv) > 3 else 4):
                text, ok = compare(first, run("base", name, PYTHONHASHSEED=str(k))[1])
                if not ok or k == 2: print(f"{name}: {len(first):,} bytes, run 1 against run {k}: {text}", flush=True)
                if not ok: bad += 1; break
        if bad: print("Base does not match itself. Fix it, or name the unstable part in `canon`, before you build a lane.")
    elif sys.argv[1] == "check":
        lane = sys.argv[3]
        for name in sys.argv[4:] or inputs:
            x, (_, y, fell) = run("base", name)[1], run(lane, name)
            text, ok = compare(x, y); bad += not ok
            note = "an EMPTY answer proves nothing; " if not x else ""
            print(f"{name}: {len(x):,} / {len(y):,} bytes, {note}fallbacks {len(fell)}: {text}", flush=True)
            for f in fell[:5]: print("  fell back:", f)
    else:
        rounds, dest, names = int(sys.argv[3]), sys.argv[4], sys.argv[5:] or list(lanes)
        rows, on = [], conf.get("time") or list(inputs)
        with open(dest, "w") as o:
            for r in range(rounds):
                jobs = [(i, l) for i in on for l in names]; random.Random(r).shuffle(jobs)
                for i, l in jobs:
                    got, _, fell = run(l, i, keep=False)
                    rows.append(dict(round=r, input=i, lane=l, load=round(os.getloadavg()[0], 1), fallbacks=len(fell), **got))
                    o.write(json.dumps(rows[-1]) + "\n"); o.flush()
        second = names[1] if len(names) > 2 else None
        print(f"| Input | Lane | Elapsed s | CPU s | Peak MB | Against {names[0]} |" + (f" Against {second} |" if second else "") + " Fallbacks |\n" + "|---" * (8 if second else 7) + "|")
        for i in on:
            med = {}
            for l in names:
                g = lambda k: [x[k] for x in rows if x["input"] == i and x["lane"] == l]
                med[l] = st.median(g("wall"))
                gain = f"{med[names[0]] / med[l]:.1f}x" if l != names[0] else ""
                if second: gain += " | " + (f"{med[second] / med[l]:.1f}x" if l not in names[:2] else "")
                print(f"| {i} | {l} | {med[l]:.3f} ({min(g('wall')):.3f}-{max(g('wall')):.3f}) | {st.median(g('cpu')):.2f} | {st.median(g('peak_mb')):.0f} | {gain} | {max(g('fallbacks'))} |")
        if min(x["wall"] for x in rows) < 0.05: print("\nSome runs are under 50 ms: their CPU and memory are not reliable. Repeat the work inside one run.")
        print(f"\n{rounds} rounds, median (min-max), load {min(x['load'] for x in rows)}-{max(x['load'] for x in rows)}.")
    sys.exit(bool(bad))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
