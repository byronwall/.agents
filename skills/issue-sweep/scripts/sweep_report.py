#!/usr/bin/env python3
"""Measure an issue sweep: issues, merged PRs, and where the tokens went.

sweep_report.py owner/repo ... --session <dir> --since <ISO> [--until <ISO>] [--skip owner/repo#N ...]
<dir> is ~/.claude/projects/<project>/<session-id>, with its .jsonl beside it.
Cost uses API price ratios: cache read by model (READ), cache write 1.25 (2 for one hour), output 5.
"""
import argparse, datetime as dt, glob, json, re, subprocess

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('repos', nargs='+')
ap.add_argument('--session', required=True)
ap.add_argument('--since', required=True)
ap.add_argument('--until')
ap.add_argument('--skip', nargs='*', default=[], help='PRs that other sessions merged')
A = ap.parse_args()
T = lambda s: dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
since, until = T(A.since), T(A.until) if A.until else dt.datetime.now(dt.timezone.utc)
# cache read price as a share of the input price: platform.claude.com/docs/en/about-claude/pricing
READ = [(r'(fable|mythos)-5-[12]', .025), (r'(opus|sonnet)-5-[56]', .05)]
read_price = lambda model: next((v for k, v in READ if re.search(k, model or '')), .1)
inside = lambda s: bool(s) and since <= T(s) < until


def gh(kind, repo, fields):
    cmd = ['gh', kind, 'list', '-R', repo, '--state', 'all', '--limit', '3000', '--json', fields]
    return json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout)


print(f"{'repo':32}{'start':>6}{'filed':>6}{'closed':>7}{'end':>5}{'PRs':>5}{'no issue':>10}")
total = [0] * 6
for repo in A.repos:
    issues = gh('issue', repo, 'createdAt,closedAt')
    opened = lambda t: sum(T(i['createdAt']) < t and (not i['closedAt'] or T(i['closedAt']) >= t) for i in issues)
    prs = [p for p in gh('pr', repo, 'number,mergedAt,closingIssuesReferences')
           if inside(p['mergedAt']) and f"{repo}#{p['number']}" not in A.skip]
    row = [opened(since), sum(inside(i['createdAt']) for i in issues), sum(inside(i['closedAt']) for i in issues),
           opened(until), len(prs), sum(not p['closingIssuesReferences'] for p in prs)]
    total = [a + b for a, b in zip(total, row)]
    print(f"{repo:32}{row[0]:6}{row[1]:6}{row[2]:7}{row[3]:5}{row[4]:5}{row[5]:10}")
print(f"{'total':32}{total[0]:6}{total[1]:6}{total[2]:7}{total[3]:5}{total[4]:5}{total[5]:10}\n")

cost = waits = after = workers_cost = 0
reloads = workers = 0
main = A.session.rstrip('/') + '.jsonl'
for f in [main] + glob.glob(A.session.rstrip('/') + '/subagents/*.jsonl'):
    seen, last, opened_pr, mine = set(), None, False, 0
    for line in open(f, errors='replace'):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        m = r.get('message')
        if r.get('type') != 'assistant' or not isinstance(m, dict) or not m.get('usage') or not inside(r.get('timestamp')):
            continue
        if m['id'] not in seen:
            seen.add(m['id'])
            u, t = m['usage'], T(r['timestamp'])
            w, rd = u.get('cache_creation_input_tokens', 0), u.get('cache_read_input_tokens', 0)
            h = (u.get('cache_creation') or {}).get('ephemeral_1h_input_tokens', 0)
            wc = 2 * h + 1.25 * (w - h)
            c = u.get('input_tokens', 0) + read_price(m.get('model')) * rd + wc + 5 * u.get('output_tokens', 0)
            mine += c
            after += c if opened_pr else 0
            # most of a large context written again after 5 idle minutes: the cache was gone
            if last and w > 30000 and w > rd and (t - last).total_seconds() > 300:
                waits += wc
                reloads += 1
            last = t
        for b in m.get('content') or []:
            if f != main and isinstance(b, dict) and b.get('name') == 'Bash' and re.search(
                    r'gh (pr create|stack submit)', b.get('input', {}).get('command', '')):
                opened_pr = True
    cost += mine
    if f != main and mine:
        workers += 1
        workers_cost += mine
if not cost:
    raise SystemExit('No usage found: check --session and --since.')
print(f"agents {workers}, cost {cost / 1e6:.0f}M input-token equivalents, orchestrator {1 - workers_cost / cost:.0%}")
print(f"reloads after a wait: {reloads}, {waits / cost:.0%} of the cost")
if workers_cost:
    print(f"worker cost after its first PR opened: {after / workers_cost:.0%}")
