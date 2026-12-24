#!/usr/bin/env python3
"""What do agents really wait for? Reads the Claude Code transcripts and adds up the time of each shell command, by repo.

  waits.py [--days 30] [--top 25] [--min-total 60] [--json FILE] REPO...

REPO is a folder. Its worktrees count as the same repo: <repo>-worktrees/*, and folders inside the repo.
Only the repos you name are read or printed.

  runs     calls where this was the only program in the command line that takes time. A program whose own calls have a
           median under 0.6 s does not count as company, nor do shell words such as cd and grep
  median, p90, total   time of those calls: from the request to its result
  mixed    calls that it shared with another slow program; their time is not counted

What the numbers hold beside the program: hooks, a wait for approval, a queue or a lock, and a busy Mac. So a row is a
lead to profile, not a measurement. Background commands and Codex sessions are not counted. A person's own clicks,
CI, servers and scheduled jobs are not here at all: look for those apart.
"""
import argparse, collections, datetime, glob, json, os, re, shlex, statistics
from concurrent.futures import ProcessPoolExecutor

QUIET = set("cd echo cat head tail grep rg sed awk ls wc sort uniq tr cut export set true false test [ [[ printf pwd mkdir "
            "sleep kill for do done if then else fi while until wait jq tee xargs find read local unset source . rm cp mv touch "
            "date pgrep pkill uptime sysctl stat du df trap wait type shift perl open passed failed which command diff comm chmod ln basename dirname lsof ps { } ( ) break continue return exit".split())
WRAP = {"time", "nohup", "env", "exec", "gtimeout", "timeout", "caffeinate", "sudo", "nice", "heavyq"}


def program(seg):
    """The program and its verb, without paths, flags and values: `pnpm vitest`, `srcly findings`, `node check.ts lint`."""
    try: w = shlex.split(seg, comments=True)
    except ValueError: w = seg.split()
    while w and (re.match(r"^\w+=", w[0]) or w[0] in WRAP or re.match(r"^[\d.]+s?$", w[0]) or w[0] in ("do", "then", "else", "if", "!", "{", "(")): w = w[1:]
    if not w or w[0] in QUIET or not re.match(r"^[\w./~$@-]+$", w[0]): return None
    name = os.path.basename(w[0]); rest = [x for x in w[1:] if not x.startswith("-")]
    if name in ("git", "gh") and "-C" in w[1:2]: rest = w[3:]
    if name in ("python", "python3", "node", "tsx", "bash", "sh", "zsh", "uv", "npx") or name.startswith("python3."):
        if "-c" in w or "-e" in w or "-" in w or "<<" in seg: return f"{name} (inline)"
        if "-m" in w: rest = w[w.index("-m") + 1:]
        elif name in ("uv", "npx") and rest[:1] == ["run"]: return program(" ".join(rest[1:])) or "uv run"
        elif not rest: return name
        return " ".join([name, os.path.basename(rest[0])] + [x for x in rest[1:2] if re.match(r"^[a-z][a-z:-]{1,20}$", x)])
    if name in ("pnpm", "npm", "yarn"):
        if "--dir" in w or "-C" in w or "--filter" in w or "-F" in w:
            i = next(i for i, x in enumerate(w) if x in ("--dir", "-C", "--filter", "-F")); rest = [x for x in w[1:i] + w[i + 2:] if not x.startswith("-")]
        if rest[:1] and rest[0] in ("exec", "run", "dlx"): rest = rest[1:]
        return " ".join([name] + rest[:1])
    return " ".join([name] + [x for x in rest[:1] if re.match(r"^[a-z][a-z:-]{1,20}$", x)])


def programs(cmd):
    cmd = re.sub(r"<<-?\s*['\"]?(\w+)['\"]?.*?\n.*?^\1$", " << ", cmd, flags=re.S | re.M)  # the body of a heredoc is not a command
    cmd = re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", lambda m: re.sub(r"[;|&\n]", " ", m[0]), cmd)  # nor is quoted text
    return list(dict.fromkeys(p for s in re.split(r"&&|\|\||[;\n|]|(?<![>&])&(?![>&])", cmd) if (p := program(s.strip()))))


def repo_of(cwd, repos):
    for r in repos:
        if cwd == r or cwd.startswith(r + "/") or cwd.startswith(r + "-worktrees/"): return os.path.basename(r)


def read(job):
    path, repos, since = job
    asked, out = {}, []
    for line in open(path, errors="replace"):
        if '"tool_use"' not in line and '"tool_result"' not in line: continue
        try: r = json.loads(line)
        except ValueError: continue
        if r.get("timestamp", "") < since: continue
        content = (r.get("message") or {}).get("content")
        for c in content if isinstance(content, list) else []:
            if c.get("type") == "tool_use" and c.get("name") == "Bash" and not c["input"].get("run_in_background"):
                if repo := repo_of(r.get("cwd") or "", repos): asked[c["id"]] = (r["timestamp"], repo, c["input"].get("command", ""))
            elif c.get("type") == "tool_result" and c.get("tool_use_id") in asked:
                a, repo, cmd = asked.pop(c["tool_use_id"])
                t = lambda s: datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
                out.append((c["tool_use_id"], repo, programs(cmd), t(r["timestamp"]) - t(a)))
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("repos", nargs="+"); p.add_argument("--days", type=int, default=30); p.add_argument("--top", type=int, default=25)
    p.add_argument("--min-total", type=float, default=60, help="hide rows under this many seconds in all"); p.add_argument("--json")
    a = p.parse_args()
    repos = sorted((os.path.realpath(os.path.expanduser(r)) for r in a.repos), key=len, reverse=True)
    if missing := [r for r in repos if not os.path.isdir(r)]: p.error(f"not a folder: {missing}")
    since = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=a.days)).strftime("%Y-%m-%dT%H:%M:%S")
    cut = datetime.datetime.now().timestamp() - a.days * 86400
    slug = lambda r: re.sub(r"[^A-Za-z0-9]", "-", r)
    files = [f for f in glob.glob(os.path.expanduser("~/.claude/projects/*/**/*.jsonl"), recursive=True)
             if any(slug(r) in f.split("/projects/")[1].split("/")[0] for r in repos) and os.path.getmtime(f) > cut]
    alone, mixed, seen, shared = collections.defaultdict(list), collections.Counter(), set(), []
    with ProcessPoolExecutor(max_workers=4) as ex:
        for rows in ex.map(read, [(f, repos, since) for f in files], chunksize=4):
            for id, repo, progs, sec in rows:
                if id in seen: continue  # a forked session holds a copy of its parent's calls
                seen.add(id)
                if len(progs) == 1: alone[repo, progs[0]].append(sec)
                elif progs: shared.append((repo, progs, sec))
    quick = {x for x in {x for _, x in alone} if statistics.median(sum((s for (_, y), s in alone.items() if y == x), [])) < .6}
    for repo, progs, sec in shared:
        slow = [x for x in progs if x not in quick]
        if len(slow) == 1: alone[repo, slow[0]].append(sec)
        else:
            for x in slow: mixed[repo, x] += 1
    print(f"{len(files)} transcripts, {len(seen)} shell calls, last {a.days} days\n")
    rows = [dict(repo=r, program=x, runs=len(s), median=round(statistics.median(s), 2), p90=round(sorted(s)[int(len(s) * .9)], 2), total=round(sum(s)), mixed=mixed[r, x]) for (r, x), s in alone.items()]
    rows.sort(key=lambda r: -r["total"])
    if a.json: json.dump(rows, open(a.json, "w"), indent=0)
    for repo in sorted({r["repo"] for r in rows}, key=lambda n: -sum(r["total"] for r in rows if r["repo"] == n)):
        print(f"## {repo}\n{'runs':>6} {'median':>8} {'p90':>8} {'total':>8} {'mixed':>6}  program")
        for r in [r for r in rows if r["repo"] == repo and r["total"] >= a.min_total][:a.top]:
            print(f"{r['runs']:>6} {r['median']:>7.1f}s {r['p90']:>7.1f}s {r['total']/60:>6.0f} m {r['mixed']:>6}  {r['program']}")
        print()
