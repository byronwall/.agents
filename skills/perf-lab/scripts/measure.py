"""Runs one command and measures its whole process tree: elapsed time, CPU, peak memory, and both over time.

Why not `time` or resource.getrusage: they miss workers that nobody waits for (a fork server's children), and they
give the largest process, not the sum. On the srcly scan rusage saw 0.4 s of CPU where the tree used 6.3 s."""
import ctypes, os, resource, signal, subprocess, threading, time

_proc = ctypes.CDLL("/usr/lib/libproc.dylib")
_c = ctypes.CDLL(None)


class _TB(ctypes.Structure):
    _fields_ = [("n", ctypes.c_uint32), ("d", ctypes.c_uint32)]


_tb = _TB()
_c.mach_timebase_info(ctypes.byref(_tb))
_tick = _tb.n / _tb.d / 1e9
_c.mach_host_self.restype = ctypes.c_uint32
_host = _c.mach_host_self()


def busy_seconds():
    """CPU seconds the whole machine has used since boot, all cores. The simpler host_statistics() is rate limited: it
    repeats an old answer for up to a second, which reads as a quiet machine."""
    n, info, size = ctypes.c_uint32(), ctypes.POINTER(ctypes.c_uint32)(), ctypes.c_uint32()
    if _c.host_processor_info(_host, 2, ctypes.byref(n), ctypes.byref(info), ctypes.byref(size)): return 0.0
    ticks = sum(info[i * 4 + j] for i in range(n.value) for j in (0, 1, 3))  # user, system, nice; not idle
    _c.vm_deallocate(ctypes.c_uint32.in_dll(_c, "mach_task_self_"), ctypes.cast(info, ctypes.c_void_p), ctypes.c_size_t(size.value * 4))
    return ticks / 100


def other_cores(seconds=0.25):
    """Cores in use right now. The load average lags by a minute; this does not."""
    a, t = busy_seconds(), time.perf_counter()
    time.sleep(seconds)
    return (busy_seconds() - a) / (time.perf_counter() - t)


def usage(pid):
    """(CPU seconds, memory MB) of a live process, or None. Memory is the footprint that Activity Monitor shows."""
    b = (ctypes.c_uint64 * 64)()
    return ((b[2] + b[3]) * _tick, b[9] / 1e6) if _proc.proc_pid_rusage(pid, 2, b) == 0 else None


def _pids(fn, arg):
    ids = (ctypes.c_int * 1024)()
    n = fn(arg, ids, ctypes.sizeof(ids))
    return [p for p in ids[: max(n, 0)] if p]


def run(cmd, cwd=None, env=None, stdout=None, every=0.005, linger=1.0, timeout=600):
    """cmd is a shell string. Returns a dict; `curve` holds time, and CPU and memory for each process."""
    seen, times, stop = {}, [], threading.Event()
    known = set()

    def look(t):
        live = set(_pids(_proc.proc_listpgrppids, p.pid))
        for q in list(known | live):  # a child that left the group still counts
            live.update(_pids(_proc.proc_listchildpids, q))
        known.update(live)
        alive = 0
        times.append(t)
        for q in known:
            u = usage(q)
            if u:
                alive += 1
                seen.setdefault(q, []).append((len(times) - 1, *u))
        return alive

    def watch():
        while not stop.wait(every):
            look(time.perf_counter() - t0)

    busy0, load = busy_seconds(), os.getloadavg()[0]
    err = open(os.devnull, "wb") if stdout is None else open(stdout + ".err", "wb")
    out = open(os.devnull, "wb") if stdout is None else open(stdout, "wb")
    wall0, t0 = time.time(), time.perf_counter()
    p = subprocess.Popen(["/bin/zsh", "-fc", "exec " + cmd if _simple(cmd) else cmd], cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err, process_group=0)
    w = threading.Thread(target=watch, daemon=True)
    w.start()
    killer = threading.Timer(timeout, lambda: os.killpg(p.pid, signal.SIGKILL))
    killer.start()
    _, status, ru = os.wait4(p.pid, 0)
    wall = time.perf_counter() - t0
    p.returncode = os.waitstatus_to_exitcode(status)
    killer.cancel()
    stop.set()
    w.join()
    busy = busy_seconds() - busy0
    end = time.perf_counter()
    left = 0
    while time.perf_counter() - end < linger:  # let helpers finish, so that they do not slow the next run
        left = sum(1 for q in known if usage(q))
        if not left:
            break
        time.sleep(0.02)
    if left:
        for q in known:
            try: os.kill(q, signal.SIGTERM)
            except OSError: pass
    out.close(); err.close()
    tree = sum(v[-1][1] for v in seen.values())
    cpu = max(tree, ru.ru_utime + ru.ru_stime)
    total = [0.0] * len(times)
    for v in seen.values():
        for i, _, mb in v: total[i] += mb
    return dict(code=p.returncode, wall=wall, cpu=cpu, peak_mb=max(total + [ru.ru_maxrss / 1e6 if not times else 0]), procs=max(len(seen), 1), load=round(load, 1),
                other=round(max(0.0, busy - cpu) / max(wall, 0.01), 2), left_behind=left, start=wall0,
                curve=dict(t=[round(t, 4) for t in times], pids={str(q): dict(i=v[0][0], cpu=[round(x[1], 4) for x in v], mb=[round(x[2], 1) for x in v]) for q, v in seen.items()}))


def _simple(cmd):
    """`exec` saves one shell process, but only works for a single plain command."""
    return not any(c in cmd for c in "&|;<>()`\n") and "=" not in cmd.split()[0]
