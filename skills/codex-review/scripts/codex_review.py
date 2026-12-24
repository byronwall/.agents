#!/usr/bin/env python3
"""Ask Codex for break-it candidates on a commit, and feed what it finds back into guidance.

    codex_review.py --repo <dir> --rev <sha|base..head> --focus <file> --ledger <run>/ledger.json [--out <file>]
    codex_review.py --repo <dir> --rev <fix-sha> --since <sha> --round 2 --focus <file> --ledger <run>/ledger.json
    codex_review.py --repo <dir> --hazards            # this repo's most common finding classes (before you write code)
    codex_review.py --repo <dir> --close <slug>       # what to change so this review's findings do not come back
    codex_review.py --repo <dir> --close all          # the same over every review in the last 90 days (repo harvest)

Codex is a second finder for the break-it pass, not a judge. It returns candidates in the break-it ledger
shape (who, holes with frequency bands, harm, what the user sees, a probe). This script merges them into the
run's ledger as untested `X` candidates, buckets them with break-it's own Swiss-cheese rule (cheese.py), and
prints the triage. Nothing Codex says blocks a merge: only a break that Claude reproduces at the real entry
point does (see the break-it skill's fix list).

- Round 1 (find) reads the whole change once.
- Rounds 2 and 3 (verify, --since) read only the fix commits (since..rev). A candidate whose file is not in
  that diff is dropped, so each round's scope shrinks instead of starting over.
- Pins the model (MODEL) and starts Codex with stdin closed.
- Appends each candidate to FINDINGS (~/.agents/review-findings.jsonl) for --hazards and --close.

Exit codes: 0 find done, or verify found no new test-bucket candidate in the fix diff; 3 verify found new
test-bucket candidates (probe them); 4 STOP (round 3 still has a test-bucket candidate with harm wrong, exposure
or loss: do not open the PR; ask Byron); 2 Codex could not run or bad arguments.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path.home() / ".agents" / "skills" / "break-it" / "scripts"))
from cheese import FREQ, HARM, bucket, triage  # noqa: E402  (one triage rule, owned by break-it)

MODEL = "gpt-6.3-astra"
EFFORT = "high"
MAX_ROUNDS = 3
STOP_HARMS = {"wrong", "exposure", "loss"}
FINDINGS = Path.home() / ".agents" / "review-findings.jsonl"
HAZARD_DAYS = 90

CLASSES = {
    "divergent-paths": "two code paths, transports or copies that must agree give different answers",
    "missing-limit": "a size, rate, count or cost limit is missing or checked on only some routes",
    "input-normalization": "encoding, whitespace, BOM, case or format handled inconsistently",
    "absent-value": "null, undefined, empty, optional or default values handled wrong",
    "unsound-inference": "an analysis proves or assumes more than the code guarantees (overrides, aliasing, escapes)",
    "concurrency": "races, ordering, retries or idempotency",
    "stale-state": "caches, memoized values or derived state not invalidated",
    "error-handling": "failures swallowed, mis-reported or turned into the wrong status",
    "security-privacy": "auth, injection, data exposure, or docs that misstate what is stored",
    "wrong-logic": "the main logic computes the wrong result on ordinary inputs",
    "docs-mismatch": "docs, help text or examples disagree with behavior",
    "other": "none of the above",
}
PREVENT = {
    "check": "a lint rule, type, assertion or script could detect this mechanically",
    "test": "a test on a shared fixture or property would catch this class",
    "standard": "a written judgement rule for this repo would stop an agent writing it",
    "architecture": "a design change (one source of truth, one entry point) would make it impossible",
    "none": "a one-off; nothing general would prevent it",
}

LADDERS = """Bands, for each hole, judged given the holes before it (how often is it open for the person who'd hit it?):
- always: true in every run of the feature (not a defense).
- routine: most users hit it in a normal week.
- occasional: some users, or every deploy, restart or second tab.
- rare: an unusual but legitimate setup or timing. `why` must start with "odd action" (a real user does it now
  and then) or "unlikely timing" (a race or coincidence), and name the person.
- contrived: hand-edited state, a private function called in an order no caller uses, an attacker the threat
  model excludes, several rare things at once, or an input shape no real user or real codebase produces.
For a tool that reads code or data (an analyzer, parser, importer), band an input shape by how often it occurs in
real inputs: count it with rg over this repo and the sibling projects it is used on, and put the count in `why`.
Zero real occurrences is contrived.

Harm, when every hole lines up:
- cosmetic: wrong text or log noise; nobody acts on it wrongly.
- recoverable: a visible failure that a retry or reload fixes.
- stuck: a visible failure the user can't get past without help.
- wrong: a silently wrong result, number or saved state.
- exposure: sensitive data or a privileged surface reachable by someone who shouldn't reach it.
- loss: user data destroyed or a write silently dropped."""

HOLE = {
    "type": "object",
    "additionalProperties": False,
    "required": ["layer", "condition", "freq", "why"],
    "properties": {
        "layer": {"type": "string", "description": "The defense layer: deployment shape, client behavior, timing, a check in the code, a user action."},
        "condition": {"type": "string", "description": "What must be true, as a situation the user would recognize."},
        "freq": {"type": "string", "enum": list(FREQ)},
        "why": {"type": "string", "description": "Required for rare and contrived; empty otherwise."},
    },
}

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["summary", "candidates", "architecture_note"],
    "properties": {
        "summary": {"type": "string", "description": "One sentence on the state of the change."},
        "architecture_note": {"type": "string", "description": "Empty unless asked for: a design change that would prevent this class of finding."},
        "candidates": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["title", "who", "holes", "harm", "user_sees", "observe", "hypothesis", "probe", "tried",
                             "in_scope", "file", "line", "fix", "class", "prevent", "prevent_detail", "covered_by_guidance"],
                "properties": {
                    "title": {"type": "string", "description": "Who does what, and what goes wrong, in one line."},
                    "who": {"type": "string", "description": "The real person and workflow that would hit it."},
                    "holes": {"type": "array", "items": HOLE},
                    "harm": {"type": "string", "enum": list(HARM)},
                    "user_sees": {"type": "string", "description": "What that person sees when it breaks, in their words."},
                    "observe": {"type": "string", "description": "Where a tester checks for the failure."},
                    "hypothesis": {"type": "string", "description": "With X and Y, Z happens, visible as W."},
                    "probe": {"type": "string", "description": "The command or steps that reproduce it at the real entry point (the running app, the real CLI, a request to the server)."},
                    "tried": {"type": "boolean", "description": "true when you ran a probe here that shows the failure."},
                    "in_scope": {"type": "boolean", "description": "true when the reviewed commits add or change the faulty code; false when it was already on the base."},
                    "file": {"type": "string", "description": "Path relative to the repository root."},
                    "line": {"type": "integer"},
                    "fix": {"type": "string"},
                    "class": {"type": "string", "enum": list(CLASSES)},
                    "prevent": {"type": "string", "enum": list(PREVENT)},
                    "prevent_detail": {"type": "string", "description": "The specific check, test, rule or design change, general enough to stop the next instance."},
                    "covered_by_guidance": {"type": "boolean", "description": "true when AGENTS.md, CODING_STANDARDS.md or a repo doc already has a rule this code breaks."},
                },
            },
        },
    },
}


def git(repo: str, *args: str) -> str:
    return subprocess.run(["git", "-C", repo, *args], stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.strip()


def repo_name(repo: str) -> str:
    """owner/name from the origin remote, the same for every clone and worktree; else the folder name."""
    url = git(repo, "remote", "get-url", "origin")
    m = re.search(r"[:/]([^/:]+/[^/]+?)(?:\.git)?/?$", url)
    return m.group(1) if m else Path(repo).resolve().name


def history(repo: str) -> list[dict]:
    if not FINDINGS.exists():
        return []
    name, since = repo_name(repo), (datetime.now(timezone.utc) - timedelta(days=HAZARD_DAYS)).isoformat()
    rows = [json.loads(l) for l in FINDINGS.read_text().splitlines() if l.strip()]
    return [r for r in rows if r["repo"] == name and r["ts"] >= since]


def hazards(repo: str, top: int = 5) -> str:
    """This repo's most common in-scope finding classes that were worth testing, with what would prevent them."""
    rows = [r for r in history(repo) if r["in_scope"] and r["class"] != "other" and r.get("bucket", "test") == "test"]
    if not rows:
        return ""
    by = defaultdict(list)
    for r in rows:
        by[r["class"]].append(r)
    out = [f"Past review findings in {repo_name(repo)} (last {HAZARD_DAYS} days, {len({r['slug'] for r in rows})} reviews), most common first:"]
    for cls, rs in sorted(by.items(), key=lambda x: (-len({r["slug"] for r in x[1]}), -len(x[1])))[:top]:
        loops = len({r["slug"] for r in rs})
        out.append(f"- {cls} ({len(rs)} findings in {loops} reviews): {CLASSES[cls]}.")
        for d, _ in Counter(r["prevent_detail"] for r in rs if r["prevent"] != "none").most_common(2):
            out.append(f"    prevent: {d}")
    return "\n".join(out)


def close(repo: str, slug: str) -> str:
    """The guidance changes this review's findings call for."""
    rows = history(repo)
    mine = [r for r in rows if (slug == "all" or r["slug"] == slug) and r["in_scope"]]
    if not mine:
        return f"No in-scope findings recorded for {slug} in {repo_name(repo)}."
    loops = defaultdict(set)
    for r in rows:
        if r["in_scope"]:
            loops[r["class"]].add(r["slug"])
    seen = set()
    act = defaultdict(list)
    for r in mine:
        key = (r["prevent"], r["prevent_detail"])
        if key in seen or r["prevent"] == "none":
            continue
        seen.add(key)
        repeat = len(loops[r["class"]]) >= 2
        label = r.get("harm") or r["severity"]
        note = f"[{label} {r['class']}{', repeat' if repeat else ''}{', guidance existed' if r['covered_by_guidance'] else ''}] {r['prevent_detail']}"
        if r.get("bucket", "test") != "test" or r.get("severity") == "P3":
            act["skip"].append(note + " (not worth a test: outside the test bucket)")
        elif r["prevent"] == "standard" and not repeat and not r["covered_by_guidance"]:
            act["skip"].append(note + " (first time in this repo: no standard yet)")
        elif r["prevent"] == "standard" and r["covered_by_guidance"]:
            act["check"].append(note + " (the written rule did not stop it: make it a check or test)")
        else:
            act[r["prevent"]].append(note)
    head = {
        "check": "Add in this PR: checks (lint rule, type, assertion, script)",
        "test": "Add in this PR: tests that cover the class, not only the instance",
        "standard": "Add to CODING_STANDARDS.md (create it if missing): judgement rules for repeat classes",
        "architecture": "Propose as a follow-up session: design changes",
        "skip": "No action yet (recorded; a second occurrence promotes it)",
    }
    out = [f"# Close the loop: {slug} ({len(mine)} in-scope findings)"]
    for k in head:
        if act[k]:
            out += ["", f"## {head[k]}", *[f"- {n}" for n in act[k]]]
    return "\n".join(out)


def severity(c: dict) -> str:
    """The old P-scale, kept for history readers: derived from the bucket and harm, never asked of Codex."""
    if c["bucket"] == "skip":
        return "P3"
    if c["bucket"] == "note" or c["harm"] in {"cosmetic", "recoverable"}:
        return "P2"
    return "P0" if c["harm"] in {"exposure", "loss"} else "P1"


def record(repo: str, slug: str, rev: str, rnd: int, cands: list[dict]) -> None:
    sha = git(repo, "rev-parse", "--short", rev.split("..")[-1]) or rev
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with FINDINGS.open("a") as f:
        for c in cands:
            row = {k: c[k] for k in ("in_scope", "title", "file", "line", "fix", "class", "prevent", "prevent_detail",
                                     "covered_by_guidance", "harm", "bucket")}
            row |= {"severity": severity(c), "reproduced": c["tried"], "input": c["hypothesis"]}
            f.write(json.dumps({"ts": ts, "repo": repo_name(repo), "slug": slug, "sha": sha, "round": rnd, **row}) + "\n")


def merge(path: Path, target: str, rnd: int, cands: list[dict]) -> list[dict]:
    """Add Codex's candidates to the run's ledger as untested X rows; return the ledger rows added."""
    data = json.loads(path.read_text()) if path.exists() else {"target": target, "candidates": []}
    taken = {c["id"] for c in data["candidates"]}
    n = sum(1 for i in taken if re.fullmatch(r"X\d+", i))
    rows = []
    for c in cands:
        n += 1
        while f"X{n}" in taken:
            n += 1
        holes = [{k: v for k, v in h.items() if v} for h in c["holes"]]
        rows.append({
            "id": f"X{n}", "title": c["title"], "who": c["who"], "holes": holes, "harm": c["harm"],
            "user_sees": c["user_sees"], "observe": c["observe"], "hypothesis": c["hypothesis"], "status": "untested",
            "source": f"codex-r{rnd}",
            "note": f"From Codex round {rnd}{' (Codex ran a probe)' if c['tried'] else ''}. `{c['file']}:{c['line']}`. "
                    f"Probe: {c['probe']} Suggested fix: {c['fix']}"
                    + ("" if c["in_scope"] else " Pre-existing on the base."),
        })
    data["candidates"] += rows
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")
    return rows


# Tool caches the sandbox can write. A read-only sandbox denied $TMPDIR and every cache, so
# "run read-only probes and tests" failed on uv, pytest and Vitest (TASK-0269, 29 write-denial flags).
CACHE_VARS = {
    "UV_CACHE_DIR": "uv", "UV_TOOL_DIR": "uv-tools", "RUFF_CACHE_DIR": "ruff", "DPRINT_CACHE_DIR": "dprint",
    "PIP_CACHE_DIR": "pip", "XDG_CACHE_HOME": "xdg", "npm_config_cache": "npm", "BUN_INSTALL_CACHE_DIR": "bun",
    "npm_config_store_dir": "pnpm-store", "COREPACK_HOME": "corepack", "MYPY_CACHE_DIR": "mypy",
}
CA_KEYCHAINS = ["/Library/Keychains/System.keychain", "/System/Library/Keychains/SystemRootCertificates.keychain"]
SCRATCH = Path(os.environ.get("TMPDIR", "/tmp")) / "codex-review"


def sandbox_args(network: bool) -> list[str]:
    """Workspace-write (the repo, $TMPDIR and caches writable); network only when the caller asks for it."""
    args = ["--sandbox", "workspace-write"]
    if network:
        args += ["-c", "sandbox_workspace_write.network_access=true"]
    return args


def sandbox_env(env: dict, base: Path) -> dict:
    """Caches under base; Node without the Keychain (NODE_USE_SYSTEM_CA crashes with SecItemCopyMatching -50)."""
    new = dict(env)
    for key, sub in CACHE_VARS.items():
        if key not in env or key == "XDG_CACHE_HOME":
            new[key] = str(base / "cache" / sub)
    new["GIT_OPTIONAL_LOCKS"] = "0"
    if new.pop("NODE_USE_SYSTEM_CA", None):
        pem = base / "ca.pem"
        if not (pem.exists() and time.time() - pem.stat().st_mtime < 86400):
            got = subprocess.run(["security", "find-certificate", "-a", "-p", *CA_KEYCHAINS], capture_output=True, timeout=30)
            if got.returncode == 0 and b"BEGIN CERTIFICATE" in got.stdout:
                pem.write_bytes(got.stdout)
        if pem.exists():
            new["NODE_EXTRA_CA_CERTS"] = str(pem)
    return new


def tracked_changes(repo: str) -> set[str]:
    """Tracked files modified in the working tree (untracked caches do not count)."""
    out = subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", repo, "status", "--porcelain", "--untracked-files=no"],
                         capture_output=True, text=True)
    return {line[3:] for line in out.stdout.splitlines()}


def run_codex(repo: str, prompt: str, out: str | None, network: bool = False) -> tuple[dict | None, str]:
    """Codex's parsed JSON answer (None if it gave none) and its full log."""
    SCRATCH.mkdir(parents=True, exist_ok=True)
    for sub in CACHE_VARS.values():
        (SCRATCH / "cache" / sub).mkdir(parents=True, exist_ok=True)
    before = tracked_changes(repo)
    with tempfile.TemporaryDirectory() as tmp:
        schema = Path(tmp, "schema.json")
        schema.write_text(json.dumps(SCHEMA))
        last = Path(tmp, "last.json")
        run = subprocess.run(
            ["codex", "exec", "-m", MODEL, "-c", f"model_reasoning_effort={EFFORT}", *sandbox_args(network),
             "-C", repo, "--output-schema", str(schema), "-o", str(last), prompt],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, env=sandbox_env(dict(os.environ), SCRATCH),
        )
        log = run.stdout + run.stderr
        edited = sorted(tracked_changes(repo) - before)
        if edited:
            warning = "Codex changed tracked files it was told not to edit (review them, keep nothing): " + ", ".join(edited)
            print(warning, file=sys.stderr)
            log += "\n" + warning
        if out:
            Path(out).write_text(log)
        try:
            return json.loads(last.read_text()), log
        except (OSError, ValueError):
            return None, log


def why_failed(log: str) -> str:
    # Codex's own errors start a line. Its transcript, in the same stream, can quote this skill's error text.
    errors = [l for l in log.splitlines() if l.startswith(("ERROR:", "warning: Model metadata for"))]
    said = "\n".join(errors)
    if "model_not_found" in said or "not supported when using Codex" in said or "Model metadata" in said:
        version = subprocess.run(["codex", "--version"], stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.strip()
        return f"{version} cannot run {MODEL}. Run `brew upgrade --cask codex`, then retry."
    if errors:
        return ("Codex stopped with an error. If it refused the review (a safety or policy filter), finish the break-it "
                "pass without Codex and say so; do not reword the input to get past it.\n" + "\n".join(dict.fromkeys(errors)))
    return "Codex gave no JSON answer:\n" + log[-3000:]


def prompt_for(args, slug: str, fixes: str) -> str:
    show = f"git show {args.rev}" if ".." not in args.rev else f"git diff {args.rev} and git log {args.rev}"
    if args.since:
        scope = (f"This is round {args.round}, a verify round. Read only the fix commits: git diff {args.since}..{args.rev}. "
                 "They answer the breaks below. Report only candidates whose faulty code is in that diff: a break the fix "
                 "introduced or a fix that does not close its break. Do not review the rest of the change again; it was "
                 f"read in round 1.\n\nBreaks these commits fix:\n{fixes or '(none listed)'}")
    else:
        scope = f"Review {args.rev} in this repository ({show}) once, as the second finder in a break-it pass."
    arch = ("\n\nThis is the last round. In architecture_note, recommend one design change that would prevent the kind of "
            "findings this review kept turning up, or say none is needed.") if args.round == MAX_ROUNDS else ""
    past = hazards(args.repo)
    past = f"\n\n{past}\nCheck these classes, but do not limit the review to them." if past else ""
    classes = "\n".join(f"- {k}: {v}" for k, v in CLASSES.items())
    prevent = "\n".join(f"- {k}: {v}" for k, v in PREVENT.items())
    return (
        f"Codex review · {slug} · r{args.round}\n\n{scope}\nDo not edit tracked files. You may run probes and tests: "
        "the repository, $TMPDIR and tool caches are writable. "
        + ("Network is on for this review. " if args.network else
           "Network is off (downloads, GitHub and localhost fail); name any check that needed it instead of retrying. ")
        + "\n\n"
        f"{Path(args.focus).read_text()}{past}\n\n"
        "Your job: find the ways a real person would break this change, as candidates for a break-it pass. Claude triages "
        "your candidates with a fixed Swiss-cheese rule and reproduces the ones worth it at the real entry point. A "
        "candidate is a story: who does what, which conditions (holes) must line up, and what harm follows. Many "
        "plausible defects are not breaks: an input no real user or real codebase produces is contrived, and saying so "
        "is part of the job. Do not inflate a band to get a candidate tested.\n\n"
        f"{LADDERS}\n\n"
        "Give at most 8 candidates, the closest to real harm first. Start with what a user hits doing the most common "
        "thing the change touches. Look for: a second actor (tab, user, retry, an edit during a long operation), "
        "lifecycle (restart, reconnect, cancel), state shape (empty, duplicate, stale, very large, old version), every "
        "variant of a union or path through every consumer, and two outputs from one fact that must agree. "
        "Leave out style, naming, comments and docs wording. Mark in_scope=false when the faulty code was already on the base. "
        "Read AGENTS.md, CLAUDE.md and CODING_STANDARDS.md if the repo has them.\n\n"
        "For each candidate, also say how the next agent would avoid writing it:\n"
        f"class:\n{classes}\nprevent (prefer check, test or architecture over standard):\n{prevent}\n"
        "prevent_detail is the specific rule, check or design change, general enough to stop the next instance. "
        "covered_by_guidance is true when a written rule already forbids it.\n\n"
        f"Return an empty candidates list when you find no break a real person would hit.{arch}"
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--rev", help="a commit SHA or base..head; never HEAD")
    ap.add_argument("--since", help="verify rounds: the SHA the fix commits start after; Codex reads only since..rev")
    ap.add_argument("--focus", help="file: the goal, what changed, and what to check")
    ap.add_argument("--ledger", help="the break-it run's ledger.json; Codex's candidates are merged into it")
    ap.add_argument("--round", type=int, default=1, help=f"1 is find; 2 to {MAX_ROUNDS} are verify rounds and need --since")
    ap.add_argument("--out", help="file for Codex's full log")
    ap.add_argument("--network", action="store_true",
                    help="give Codex network (package downloads, a localhost app, public URLs); off by default")
    ap.add_argument("--hazards", action="store_true", help="print this repo's most common finding classes and exit")
    ap.add_argument("--close", metavar="SLUG", help="print the guidance changes this review's findings call for and exit")
    args = ap.parse_args()

    if args.hazards:
        print(hazards(args.repo) or f"No findings recorded yet for {repo_name(args.repo)}.")
        return 0
    if args.close:
        print(close(args.repo, args.close))
        return 0
    if not args.rev or not args.focus or not args.ledger:
        print("--rev, --focus and --ledger are required for a review.", file=sys.stderr)
        return 2
    if re.search(r"(^|\.\.)HEAD", args.rev) or (args.since and "HEAD" in args.since):
        print("Pin --rev and --since to SHAs (git rev-parse --short HEAD): HEAD moves while you fix.", file=sys.stderr)
        return 2
    if not 1 <= args.round <= MAX_ROUNDS:
        print(f"Reviews stop at round {MAX_ROUNDS}. Open the PR and list the open findings under ## Open findings.", file=sys.stderr)
        return 2
    if (args.round > 1) != bool(args.since):
        print("Round 1 reads the whole change and takes no --since. Rounds 2 and 3 read only the fix commits and need --since.", file=sys.stderr)
        return 2

    ledger = Path(args.ledger)
    fixes = ""
    if args.since and ledger.exists():
        rows = [c for c in json.loads(ledger.read_text())["candidates"] if c.get("fix")]
        fixes = "\n".join(f"- {c['id']}: {c['title']} Fix: {c['fix']}" for c in rows)
    slug = re.sub(r"^codex-focus-", "", Path(args.focus).stem)
    ans, log = run_codex(args.repo, prompt_for(args, slug, fixes), args.out, args.network)
    if ans is None:
        print(why_failed(log), file=sys.stderr)
        return 2

    cands = ans["candidates"]
    if args.since:
        touched = set(git(args.repo, "diff", "--name-only", f"{args.since}..{args.rev}").splitlines())
        kept = [c for c in cands if c["file"] in touched]
        if len(kept) < len(cands):
            print(f"Dropped {len(cands) - len(kept)} candidate(s) outside the fix diff ({args.since}..{args.rev}).\n")
        cands = kept
    for c in cands:
        c["bucket"] = bucket({"holes": c["holes"], "harm": c["harm"]})[0]
    record(args.repo, slug, args.rev, args.round, cands)
    rows = merge(ledger, f"{repo_name(args.repo)} {args.rev}", args.round, cands)

    test = [c for c in cands if c["bucket"] == "test" and c["in_scope"]]
    print(f"# Codex round {args.round} ({'find' if args.round == 1 else 'verify'}): {len(rows)} candidates added to {ledger}, "
          f"{len(test)} in scope in the test bucket\n\n{ans['summary']}\n")
    if rows:
        print(triage({"candidates": rows}))
    if ans["architecture_note"].strip():
        print(f"\n## Architecture note\n\n{ans['architecture_note'].strip()}")
    if args.round == 1:
        return 0
    if args.round == MAX_ROUNDS and any(c["harm"] in STOP_HARMS for c in test):
        print("\n# STOP: human review needed\n\nThe last verify round still finds a test-bucket break with harm wrong, "
              "exposure or loss in the fix commits. Probe it at the entry point. If it breaks, the fixes keep missing or the design "
              "is wrong: do not open the PR or fix it again. Send Byron the ledger, this output and the branch, and wait.")
        return 4
    return 3 if test else 0


if __name__ == "__main__":
    sys.exit(main())
