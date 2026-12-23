#!/usr/bin/env python3
"""Swiss-cheese ledger for a break-it pass.

The ledger is a JSON file of candidate breakages. Each candidate lists the
holes (conditions) that must line up for harm, the harm itself, and, once
tested, what happened. This script applies one fixed rule to every candidate,
so two agents triaging the same ledger put each candidate in the same bucket.

    cheese.py triage ledger.json            # Markdown triage table, sorted
    cheese.py results ledger.json           # Markdown results table for the report
    cheese.py draft ledger.json C3 > c3.draft   # Swiss-cheese diagram for one candidate
    cheese.py check ledger.json             # permissive work-in-progress check
    cheese.py finish ledger.json            # verify receipts, entry-point reach, fix-commit reruns, srcly receipts,
                                            # changed-line survivors, landed tests and properties; print breaks that
                                            # count, fix list, gaps and the mutation denominator

See references/example-ledger.json for a worked example.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

# How often a hole is open for the person who would hit it, judged *given the
# holes before it in the list* (conditional, the way the slices stack).
FREQ = {
    "always": 0,      # true in every run of the feature; not a defense at all
    "routine": 1,     # most users hit it in a normal week
    "occasional": 2,  # some users, or every deploy/restart/second tab
    "rare": 3,        # needs an unusual but legitimate setup or timing ("odd action" scores 2; see hole_score)
    "contrived": 5,   # needs hand-edited state, an attacker the threat model excludes, or several rare things at once
}

# What happens when every hole lines up. Order matters: higher is worse.
HARM = {
    "cosmetic": 0,     # wrong text, log noise; nobody acts on it wrongly
    "recoverable": 1,  # visible failure, a retry or reload fixes it
    "stuck": 2,        # visible failure the user can't get past without help
    "wrong": 3,        # silently wrong result, grade, number or saved state
    "exposure": 4,     # data or a privileged surface reachable by someone who shouldn't reach it
    "loss": 4,         # user data destroyed or a write silently dropped
}

# Largest "distance to harm" (sum of hole scores) that still earns a test, per harm.
TEST_WITHIN = {"cosmetic": 1, "recoverable": 2, "stuck": 3, "wrong": 5, "exposure": 6, "loss": 6}
# Beyond the test line, up to this much further, the candidate is noted as accepted risk.
NOTE_MARGIN = 3

STATUSES = {"untested", "held", "broke", "broke-below", "inconclusive", "skipped"}
BASES = {"same", "differs", "n/a", ""}
# Where a tested candidate was exercised: the real entry point, the real code path in-process, or one function.
REACHED = {"entry", "stack", "unit"}
RARE_WHY = ("odd action", "unlikely timing")


def hole_score(h: dict) -> int:
    """A rare hole opened by an odd but real user action counts one band closer: the person who hits it can't
    recover by understanding what happened. Rare by unlikely timing keeps its band."""
    if h["freq"] == "rare" and str(h.get("why", "")).lower().startswith("odd action"):
        return FREQ["occasional"]
    return FREQ[h["freq"]]


def distance(c: dict) -> int:
    return sum(hole_score(h) for h in c["holes"])


def layers(c: dict) -> int:
    """Holes that are real defenses: an 'always' hole is no slice at all."""
    return sum(1 for h in c["holes"] if h["freq"] != "always")


def bucket(c: dict) -> tuple[str, str]:
    """Return (bucket, reason). Buckets: test, note, skip."""
    if c.get("bucket"):
        return c["bucket"], c.get("bucket_reason", "set by hand")
    harm = c["harm"]
    d = distance(c)
    contrived = [h for h in c["holes"] if h["freq"] == "contrived"]
    if contrived and HARM[harm] < 4:
        return "skip", f"needs a contrived condition ({contrived[0]['condition']}) for a {harm} harm"
    if contrived:
        return "note", f"{harm} harm, but only through a contrived condition ({contrived[0]['condition']})"
    if d <= TEST_WITHIN[harm]:
        return "test", f"{layers(c)} slice(s), distance {d} within {TEST_WITHIN[harm]} for {harm}"
    if d <= TEST_WITHIN[harm] + NOTE_MARGIN:
        return "note", f"distance {d} past the test line ({TEST_WITHIN[harm]}) for {harm}"
    return "skip", f"distance {d} far past the test line ({TEST_WITHIN[harm]}) for {harm}"


ORDER = {"test": 0, "note": 1, "skip": 2}


def load(path: str) -> dict:
    data = json.loads(Path(path).read_text())
    errors = validate(data)
    if errors:
        for e in errors:
            print(f"error: {e}", file=sys.stderr)
        sys.exit(1)
    return data


def validate(data: dict) -> list[str]:
    errs = []
    seen = set()
    for i, c in enumerate(data.get("candidates", [])):
        cid = c.get("id") or f"#{i}"
        if cid in seen:
            errs.append(f"{cid}: duplicate id")
        seen.add(cid)
        for key in ("title", "holes", "harm"):
            if key not in c:
                errs.append(f"{cid}: missing {key}")
        if c.get("harm") not in HARM:
            errs.append(f"{cid}: harm must be one of {', '.join(HARM)}")
        if not c.get("holes"):
            errs.append(f"{cid}: needs at least one hole")
        for h in c.get("holes", []):
            if h.get("freq") not in FREQ:
                errs.append(f"{cid}: hole {h.get('condition')!r} freq must be one of {', '.join(FREQ)}")
            if not h.get("condition"):
                errs.append(f"{cid}: a hole has no condition")
        status = c.get("status", "untested")
        if status not in STATUSES:
            errs.append(f"{cid}: status must be one of {', '.join(sorted(STATUSES))}")
        if c.get("base", "") not in BASES:
            errs.append(f"{cid}: base must be same, differs or n/a")
        if c.get("reached", "entry") not in REACHED:
            errs.append(f"{cid}: reached must be one of {', '.join(sorted(REACHED))}")
        if status == "held" and not c.get("control"):
            errs.append(f"{cid}: held with no control; show the probe can fail (see SKILL.md, Test)")
        if status in {"held", "broke", "broke-below"} and not c.get("evidence"):
            errs.append(f"{cid}: {status} with no evidence file")
        if status in {"broke", "broke-below"} and not c.get("base"):
            errs.append(f"{cid}: {status} but base not checked (same | differs | n/a)")
    return errs


def artifact_errors(run: Path, paths: object, label: str) -> list[str]:
    if not isinstance(paths, list) or not paths:
        return [f"{label}: expected a nonempty list of run-relative files"]
    errors = []
    for name in paths:
        if not isinstance(name, str) or not name.strip() or Path(name).is_absolute():
            errors.append(f"{label}: expected a run-relative file, got {name!r}")
            continue
        try:
            path = (run / name).resolve()
            if not path.is_relative_to(run):
                errors.append(f"{label}: {name!r} is outside the run directory")
            elif not path.is_file():
                errors.append(f"{label}: missing file {name!r}")
            else:
                with path.open("rb") as evidence:
                    if not evidence.read(1):
                        errors.append(f"{label}: empty file {name!r}")
        except (OSError, RuntimeError, ValueError) as exc:
            errors.append(f"{label}: cannot read {name!r}: {exc}")
    return errors


# ---------- srcly receipts, changed-line survivors, landed tests and properties (SKILL.md step 4) ----------

# A property's seed must be fixed in the file itself (not in a comment), so a rerun tries the same inputs.
FIXED_SEED = re.compile(r"derandomize\s*=\s*True|@seed\(\s*\d+|\bseed\s*[:=]\s*\d+")
PROPERTY_CALL = re.compile(r"@given\(|\bfc\.(?:async)?[Pp]roperty\(")
RECEIPT_KEYS = ("srcly", "command", "started", "counts", "checkout")
OUTCOMES = ("killed", "survived", "timeout", "not-a-kill")


def read_receipt(run: Path, name: object, label: str) -> tuple[dict | None, list[str]]:
    if not isinstance(name, str):
        return None, [f"{label}: expected a run-relative receipt file, got {name!r}"]
    errors = artifact_errors(run, [name], label)
    if errors:
        return None, errors
    try:
        receipt = json.loads((run / name).read_text())
    except (OSError, ValueError) as exc:
        return None, [f"{label}: {name!r} is not a srcly JSON receipt: {exc}"]
    if not isinstance(receipt, dict) or receipt.get("schema") != 1 or \
            not ("rows" in receipt or "na" in receipt or isinstance(receipt.get("functions"), list)):
        return None, [f"{label}: {name!r} is not a srcly receipt (schema 1 with rows or na); "
                      "write it with srcly mutate --receipt"]
    missing = [k for k in RECEIPT_KEYS if k not in receipt]
    if missing:
        return None, [f"{label}: {name!r} lacks {', '.join(missing)}; keep srcly's --receipt file as it wrote it"]
    tally = {k: 0 for k in OUTCOMES}
    for row in mutant_rows(receipt):
        tally[row.get("outcome")] = tally.get(row.get("outcome"), 0) + 1
    counts = receipt.get("counts") if isinstance(receipt.get("counts"), dict) else {}
    if any(tally.get(k, 0) != counts.get(k, 0) for k in OUTCOMES):
        return None, [f"{label}: {name!r} counts {counts} do not match its rows {tally}; "
                      "keep srcly's --receipt file as it wrote it"]
    return receipt, []


def units(receipt: dict) -> list[dict]:
    """The one-function receipts in a receipt: itself, or each of a whole-diff run's `functions` (srcly --changed or
    several --at), which keep `checkout`, `command` and `tests` once at the top."""
    fns = receipt.get("functions")
    if not isinstance(fns, list):
        return [receipt]
    shared = {k: receipt[k] for k in ("checkout", "command", "tests") if k in receipt}
    return [{**shared, **f} for f in fns if isinstance(f, dict)]


def unit_rows(receipt: dict) -> list[tuple[dict, dict]]:
    out = []
    for unit in units(receipt):
        rows = unit.get("rows")
        out += [(unit, r) for r in rows if isinstance(r, dict) and r.get("kind") != "control"] \
            if isinstance(rows, list) else []
    return out


def mutant_rows(receipt: dict) -> list[dict]:
    return [r for _, r in unit_rows(receipt)]


def row_ids(row: dict) -> set[str]:
    return {str(row[k]) for k in ("id", "replay", "replayed_as") if row.get(k)}


def head_of(receipt: dict) -> str:
    return str((receipt.get("checkout") or {}).get("head", ""))


def same_commit(a: str, b: str) -> bool:
    return bool(a) and bool(b) and (a.startswith(b) or b.startswith(a))


def test_file_of(node: str) -> str:
    """The file part of a failing test name in any runner's words: pytest `a/b.py::t`, Vitest `a/b.ts > t`."""
    return Path(re.split(r"::| > ", str(node), maxsplit=1)[0].strip()).name


def kill_errors(run: Path, receipt_names: object, ids: list[str], test_file: str, head: str, label: str) -> list[str]:
    """Proof receipts (one name or a list) must show each mutant killed by a failing test in test_file, after a
    passing baseline and a killed control, on the commit the sweep ran on."""
    names = [receipt_names] if isinstance(receipt_names, str) else receipt_names
    if not isinstance(names, list) or not names:
        return [f"{label}: needs receipt, the srcly receipt of the proof run, in the run folder"]
    errors, rows, only_this = [], [], {}
    for name in names:
        receipt, errs = read_receipt(run, name, label)
        errors += errs
        if receipt is None:
            continue
        if receipt.get("na") and not isinstance(receipt.get("functions"), list):
            errors.append(f"{label}: {name} is N/A ({receipt['na']}); the new test must pass on the original "
                          "(srcly's baseline) before it can kill anything")
            continue
        listed = [Path(t).name for t in receipt.get("tests", [])]
        if Path(test_file).name not in listed:
            errors.append(f"{label}: {name} did not run {Path(test_file).name} (tests: {sorted(listed)})")
        if not same_commit(head_of(receipt), head):
            errors.append(f"{label}: {name} ran on {head_of(receipt)[:10] or 'no commit'}, "
                          f"but the sweep ran on {head[:10] or 'no commit'}")
        # node --test names failures without their file; with only the new test listed, any failure is its own.
        only_this[name] = listed == [Path(test_file).name]
        rows += [(name, unit, r) for unit, r in unit_rows(receipt)]
    if errors:
        return errors
    for mid in ids:
        found = [(n, u, r) for n, u, r in rows if mid in row_ids(r)]
        if not found:
            errors.append(f"{label}: no row for mutant {mid} in {', '.join(names)}; rerun that mutant with "
                          "--tests <this file>")
            continue
        name, unit, row = next(((n, u, r) for n, u, r in found if r.get("outcome") == "killed"), found[0])
        if (unit.get("control") or {}).get("outcome") != "killed":
            errors.append(f"{label}: the control of {unit.get('symbol') or 'the function'} in {name} was not killed, "
                          "so its verdicts mean nothing")
        elif row.get("outcome") != "killed":
            errors.append(f"{label}: mutant {mid} {row.get('outcome')} in {name}; the test must kill it")
        elif not (only_this[name] and row.get("failed")) and \
                not any(test_file_of(f) == Path(test_file).name for f in row.get("failed", [])):
            errors.append(f"{label}: mutant {mid} was killed in {name}, but not by {Path(test_file).name} "
                          f"(failed: {row.get('failed', [])[:3]})")
    return errors


def changed_functions(run: Path, name: object) -> tuple[list[dict], list[str]]:
    """The changed code functions from a saved `srcly changes --json` file."""
    if not isinstance(name, str):
        return [], ["mutation: changes needs the saved `srcly changes ... --json` output, in the run folder, "
                    "so finish can check every changed function was swept"]
    errors = artifact_errors(run, [name], "mutation changes")
    if errors:
        return [], errors
    try:
        payload = json.loads((run / name).read_text())
        chunks = payload.get("chunks", [])
    except (OSError, ValueError, AttributeError) as exc:
        return [], [f"mutation changes: {name!r} is not srcly changes --json output: {exc}"]
    fns = [c for c in chunks if isinstance(c, dict) and c.get("kind") == "function" and c.get("fileClass") == "code"]
    # srcly 1.22.0 could list functions from merged branches outside the net diff.
    # Filter through changedPaths.rows for compatibility with its output.
    rows = (payload.get("changedPaths") or {}).get("rows") if isinstance(payload.get("changedPaths"), dict) else None
    paths = {r.get("path") for r in rows if isinstance(r, dict)} if isinstance(rows, list) else set()
    return ([f for f in fns if f.get("path") in paths] if paths else fns), []


def same_function(fn: dict, unit: dict) -> bool:
    """A one-function receipt (or a srcly --changed skip) is the changed function's when its file is the function's
    and its lines hold the function's start, or, with no lines, its symbol names the function."""
    f, lines = str(unit.get("file", "")), unit.get("lines")
    if not f or not str(fn.get("path", "")).endswith(f):
        return False
    if isinstance(lines, list) and len(lines) == 2:
        return lines[0] <= int(fn.get("startLine", -1)) <= lines[1]
    return str(unit.get("symbol", "")).split("@")[0].split(".")[-1] == str(fn.get("name", "")).split(".")[-1]


def swept_by(fn: dict, receipt: dict) -> bool:
    return any(same_function(fn, unit) for unit in units(receipt))


def srcly_skipped(fn: dict, receipt: dict) -> str:
    """The reason a srcly --changed run gave for leaving this function out (its `changed.skipped`), if any."""
    skipped = (receipt.get("changed") or {}).get("skipped") if isinstance(receipt.get("changed"), dict) else None
    for s in skipped if isinstance(skipped, list) else []:
        if isinstance(s, dict) and same_function(fn, s) and str(s.get("why", "")).strip():
            return str(s["why"])
    return ""


def in_ranges(line: object, ranges: object) -> bool | None:
    """Whether a mutant's line is inside the function's changed_lines ([[a, b], ...]); None when the receipt has none."""
    if not isinstance(ranges, list) or not isinstance(line, int):
        return None
    return any(isinstance(r, list) and len(r) == 2 and r[0] <= line <= r[1] for r in ranges)


def in_scope(unit: dict, row: dict) -> bool:
    """A survivor the reviewer must answer: on a line the change touched, or a mutant written against a defense. With
    no changed_lines in the receipt (a run without --base) nothing says it is off the change, so it is in scope."""
    return row.get("source") in {"patch", "replace"} or in_ranges(row.get("line"), unit.get("changed_lines")) is not False


def landed_errors(test: dict, top: str, label: str) -> list[str]:
    """A proven test must be in the pull request: `commit` holds the file, or `not_landed` says why it can't."""
    if str(test.get("not_landed", "")).strip():
        return []
    commit = str(test.get("commit", "")).strip()
    if not commit:
        return [f"{label}: needs commit, the pull request commit that adds it, or not_landed with why it can't go in"]
    if not top or not Path(top).is_dir():
        return []  # the checkout is gone, so the commit can't be looked up
    git = subprocess.run(["git", "-C", top, "show", "--format=", "--name-only", commit], capture_output=True, text=True)
    if git.returncode:
        return [f"{label}: commit {commit!r} is not in {top}"]
    if Path(test["file"]).name not in {Path(f).name for f in git.stdout.splitlines()}:
        return [f"{label}: commit {commit} does not touch {Path(test['file']).name}"]
    return []


def mutation(data: dict, run: Path) -> tuple[list[str], list[str]]:
    """Check the ledger's `mutation` section against its srcly receipts. Returns (errors, summary lines)."""
    m = data.get("mutation")
    if not isinstance(m, dict):
        return ["ledger needs mutation: the srcly changes list, the sweep's receipts and each changed-line survivor "
                "(SKILL.md step 4)"], []
    fns, errors = changed_functions(run, m.get("changes"))
    unswept = m.get("unswept") if isinstance(m.get("unswept"), dict) else {}
    if m.get("skipped"):
        if fns:
            errors.append(f"mutation: skipped, but srcly changes lists {len(fns)} changed code function(s); sweep "
                          "them, or name each in unswept with why")
        if m.get("receipts"):
            errors.append("mutation: skipped and receipts both set; keep one")
        return errors, [f"Mutation: not swept: {m['skipped']}"]
    names = m.get("receipts")
    if isinstance(names, list) and not names and fns and all(
            str(unswept.get(f"{fn.get('path')}::{fn.get('name')}", "")).strip() for fn in fns):
        # No function could be swept (no srcly runner reaches the package, say), and each one says why.
        reasons = sorted({str(unswept[f"{fn.get('path')}::{fn.get('name')}"]).strip() for fn in fns})
        return errors, [f"Mutation: {len(fns)} changed function(s), none swept: {'; '.join(reasons[:3])}"]
    if not isinstance(names, list) or not names:
        return errors + ["mutation: receipts needs the srcly --receipt files of the sweep and the defense mutants"], []
    proofs = set()
    for t in m.get("survivors", []) if isinstance(m.get("survivors"), list) else []:
        if isinstance(t, dict) and isinstance(t.get("test"), dict):
            r = t["test"].get("receipt")
            proofs |= {r} if isinstance(r, str) else set(r if isinstance(r, list) else [])
    for p in m.get("properties", []) if isinstance(m.get("properties"), list) else []:
        if isinstance(p, dict):
            r = p.get("receipt")
            proofs |= {r} if isinstance(r, str) else set(r if isinstance(r, list) else [])
    receipts, heads, na = {}, set(), 0
    for name in names:
        if name in proofs:
            errors.append(f"mutation receipt: {name} proves a test or property; keep proof receipts out of receipts, "
                          "which hold only the sweep and the defense mutants")
            continue
        receipt, errs = read_receipt(run, name, "mutation receipt")
        errors += errs
        if receipt is None:
            continue
        receipts[name] = receipt
        na += sum(bool(u.get("na")) for u in units(receipt))
        heads.add(head_of(receipt))
    target = data.get("target") if isinstance(data.get("target"), dict) else {}
    head = str(target.get("head", "")) or (next(iter(heads)) if len(heads) == 1 else "")
    if not all(same_commit(h, head) for h in heads):
        errors.append(f"mutation: the receipts ran on {len(heads)} commits ({', '.join(sorted(h[:10] for h in heads))})"
                      f"{f'; target.head is {head[:10]}' if target.get('head') else ''}; sweep the pinned head only")
    for fn in fns:
        key = f"{fn.get('path')}::{fn.get('name')}"
        if not any(swept_by(fn, r) for r in receipts.values()):
            if not str(unswept.get(key, "")).strip() and not any(srcly_skipped(fn, r) for r in receipts.values()):
                errors.append(f"mutation: changed function {key} has no receipt; sweep it, or give the reason in "
                              f"unswept[{key!r}] (over the cap, no test runner reaches it)")
    # One row per mutant run. srcly can give two mutants one id, so rows stay rows; an id is a survivor when any
    # sweep row with it survived, so a later receipt cannot erase a survivor.
    rows = [(n, u, r) for n, rec in receipts.items() for u, r in unit_rows(rec)]
    survivors = {str(r.get("id")) for _, _, r in rows if r.get("outcome") == "survived"}
    scope = {str(r.get("id")) for _, u, r in rows if r.get("outcome") == "survived" and in_scope(u, r)}
    top = next((str((r.get("checkout") or {}).get("top") or "") for r in receipts.values()), "")
    answered, landed, unlanded, explained = set(), set(), set(), set()
    for t in m.get("survivors", []) if isinstance(m.get("survivors"), list) else []:
        if not isinstance(t, dict):
            errors.append(f"mutation: survivors holds {t!r}, not an object")
            continue
        mids = [str(i) for i in t["ids"]] if isinstance(t.get("ids"), list) else [str(t["id"])] if t.get("id") else []
        label = f"survivor {', '.join(mids[:4]) or '?'}"
        if not mids:
            errors.append(f"{label}: needs id, or ids for several mutants of one statement")
        for mid in mids:
            if mid in answered:
                errors.append(f"{label}: {mid} is listed twice")
            if mid not in survivors:
                errors.append(f"{label}: no survived row for {mid} in the receipts")
        answered |= set(mids)
        test = t.get("test")
        if test is None:
            if not str(t.get("why", "")).strip():
                errors.append(f"{label}: needs test (proved with srcly and committed) or why, one line that says why "
                              "it gets none")
            explained |= set(mids)
            continue
        if not isinstance(test, dict) or not isinstance(test.get("file"), str):
            errors.append(f"{label}: test needs file (the new test, copied to the run folder), receipt (the srcly run "
                          "that proves it) and commit")
            continue
        errs = artifact_errors(run, [test["file"]], f"{label} test") + \
            kill_errors(run, test.get("receipt"), mids, test["file"], head, f"{label} test") + \
            landed_errors(test, top, f"{label} test")
        errors += errs
        if not errs:
            (unlanded if str(test.get("not_landed", "")).strip() else landed).update(mids)
    missing = sorted(scope - answered)
    if missing:
        errors.append(f"mutation: {len(missing)} survivor(s) on changed lines with no test or why: "
                      f"{', '.join(missing[:8])}{' …' if len(missing) > 8 else ''}")
    props = m.get("properties") if isinstance(m.get("properties"), list) else []
    killing, counted = set(), 0
    for i, p in enumerate(props):
        if not isinstance(p, dict):
            errors.append(f"mutation: properties holds {p!r}, not an object")
            continue
        label = f"property {i + 1}"
        if not str(p.get("claim", "")).strip():
            errors.append(f"{label}: needs claim, the law the change promises, quoted with where it is promised")
        f = p.get("file")
        if not isinstance(f, str) or artifact_errors(run, [f], label):
            errors.append(f"{label}: file must be the property test, kept in the run folder")
            continue
        code = "\n".join(line for line in (run / f).read_text(errors="replace").splitlines()
                         if not line.lstrip().startswith(("#", "//")))
        if not PROPERTY_CALL.search(code):
            errors.append(f"{label}: {f} has no @given( or fc.property(; a property generates its inputs")
        if not FIXED_SEED.search(code):
            errors.append(f"{label}: {f} has no fixed seed in code (Hypothesis @settings(derandomize=True) or "
                          "@seed(N); fast-check fc.assert(prop, { seed: N }))")
        oracle = str(p.get("oracle", "")).strip()
        if not oracle or oracle not in code:
            errors.append(f"{label}: oracle must name the reader on the other side of the boundary that the "
                          f"property asserts through, as {f} calls it (got {oracle!r})")
        kills = [str(k) for k in p.get("kills", [])] if isinstance(p.get("kills"), list) else []
        if not any(k in survivors for k in kills):
            errors.append(f"{label}: counts only when it kills a mutant the sweep left alive: list at least one "
                          "survivor's id in kills, or drop it and say in the report that it held without killing one")
            continue
        errs = kill_errors(run, p.get("receipt"), kills, f, head, label)
        errors += errs
        if not errs:
            killing |= set(kills)
            counted += 1
    outcomes = {}
    for _, _, r in rows:
        outcomes[r.get("outcome")] = outcomes.get(r.get("outcome"), 0) + 1
    summary = [
        f"Mutation: {len(fns)} changed function(s), {len(fns) - sum(1 for fn in fns if not any(swept_by(fn, r) for r in receipts.values()))} swept; "
        f"{len(rows)} mutants in {len(receipts)} receipt(s): {outcomes.get('killed', 0)} killed, "
        f"{outcomes.get('survived', 0)} survived, {outcomes.get('timeout', 0)} timeout, "
        f"{outcomes.get('not-a-kill', 0)} not a kill; {na} N/A run(s)",
        f"Survivors to answer (changed lines and defense mutants): {len(scope)}; {len(landed)} killed by a test in "
        f"the pull request, {len(unlanded)} by a test left out of it, {len(explained)} explained; "
        f"{len(survivors - scope)} on lines the change does not touch, not read",
        f"Properties proven to kill a survivor: {counted} of {len(props)}, killing {len(killing)} mutant(s)",
    ]
    return errors, summary


def finish(data: dict, run: Path) -> int:
    errors = validate(data)
    merrors, msummary = mutation(data, run)
    errors += merrors
    gaps = []
    # Diagrams are a required output (SKILL.md step 5): a boundary diagram plus one per serious break.
    # The run folder, then each folder above it up to the task folder (tasks/TASK-NNNN/), whose diagrams/ the review gate uses.
    drafts = list(run.rglob("*.draft"))
    for up in list(run.parents)[:3]:
        drafts += list(up.glob("diagrams/*.draft"))
        if up.name.startswith("TASK-"):
            break
    if not drafts:
        errors.append("no .draft diagram found in the run folder or its task's diagrams/ folder; "
                      "SKILL.md step 5 requires a boundary diagram and a Swiss-cheese diagram per serious break "
                      "(a run that skips them is not finished)")
    if not data.get("candidates"):
        errors.append("ledger needs at least one candidate")
    tested = reached_entry = 0
    fixes, counted, minor, no_route, pre_existing = [], [], [], [], []
    for index, c in enumerate(data.get("candidates", [])):
        cid = c.get("id") or f"#{index}"
        status = c.get("status")
        if not c.get("id"):
            errors.append(f"{cid}: missing candidate id")
        if status is None:
            errors.append(f"{cid}: missing explicit status")
        elif status == "skipped":
            errors.append(f"{cid}: record an untried candidate as untested with a reason in note")
        elif status in {"untested", "inconclusive"}:
            note = c.get("note")
            if not isinstance(note, str) or not note.strip():
                errors.append(f"{cid}: {status} needs a reason in note")
            else:
                gaps.append(f"- {cid} {c.get('title', '')} ({status}): {note}")
        elif status in {"held", "broke", "broke-below"}:
            tested += 1
            reached = c.get("reached")
            if reached not in REACHED:
                errors.append(f"{cid}: reached must say where it was exercised: entry, stack or unit")
            elif reached == "entry":
                reached_entry += 1
            if status == "broke" and reached in {"stack", "unit"}:
                errors.append(f"{cid}: broke only at {reached}; record broke-below until the same input breaks "
                              "at the real entry point (SKILL.md, Test)")
            if status == "broke-below" and not str(c.get("note", "")).strip():
                errors.append(f"{cid}: broke-below needs a note saying what it would take to reach the entry point")
            if not str(c.get("user_sees", "")).strip():
                errors.append(f"{cid}: missing user_sees, what the person in who sees, in their words")
            # A pre-existing hole this change makes reachable counts as new (SKILL.md, Verify).
            new = c.get("base") in {"differs", "n/a"} or bool(str(c.get("newly_reachable", "")).strip())
            if status in {"broke", "broke-below"}:
                route = str(c.get("route", "")).strip()
                line = f"- {cid} {c.get('title', '')}"
                if status == "broke-below" and not route:
                    errors.append(f"{cid}: broke-below needs route: the real caller or actor that reaches this hole "
                                  "from the entry point, or \"none\" (then it is accepted risk, not a break)")
                if c.get("harm") == "cosmetic":
                    minor.append(line)
                elif status == "broke-below" and route.lower() == "none":
                    no_route.append(line)
                elif c.get("base") == "same" and not new:
                    issue = str(c.get("issue", "")).strip()
                    if not issue:
                        errors.append(f"{cid}: a pre-existing {c.get('harm')} break needs issue: a drafted issue path "
                                      "or tracker key, or newly_reachable if this change opens the route to it")
                    else:
                        pre_existing.append(f"{line}: {issue}")
                else:
                    counted.append(line)
            if status == "broke" and new and c.get("harm") != "cosmetic":
                fix = str(c.get("fix", "")).strip()
                if not fix:
                    errors.append(f"{cid}: a new {c.get('harm')} break needs fix: what closes it and who owns it")
                else:
                    fixes.append(f"- {cid} {c.get('title', '')}: {fix}")
            if not re.fullmatch(r"[0-9a-fA-F]{7,64}", str(c.get("revision", ""))):
                errors.append(f"{cid}: revision needs the tested commit SHA")
            for field in ("reproduce", "expected", "observed"):
                if not isinstance(c.get(field), str) or not c[field].strip():
                    errors.append(f"{cid}: missing {field}")
            errors.extend(artifact_errors(run, c.get("evidence"), f"{cid} evidence"))
            if status == "held":
                control = c.get("control")
                if not isinstance(control, dict):
                    errors.append(f"{cid}: held needs a control receipt")
                    continue
                if control.get("outcome") != "failure-observed":
                    errors.append(f"{cid}: control must reach the probe and observe the target failure")
                if not isinstance(control.get("observed"), str) or not control["observed"].strip():
                    errors.append(f"{cid}: missing control observation")
                errors.extend(artifact_errors(run, control.get("evidence"), f"{cid} control evidence"))
    for c in data.get("candidates", []):
        for h in c.get("holes", []):
            if h.get("freq") == "rare" and not str(h.get("why", "")).lower().startswith(RARE_WHY):
                errors.append(f"{c.get('id')}: rare hole {h.get('condition')!r} needs why starting "
                              "'odd action' or 'unlikely timing'")
    # Fix commits get their own probes (SKILL.md, Verify): F rows rerun the fixed candidate's probe and one
    # neighboring shape on the fix commit, because fixes for break-it findings are where regressions hid.
    candidates = data.get("candidates", [])
    ids = {c.get("id") for c in candidates}
    regressions = []
    for c in candidates:
        cid = str(c.get("id", ""))
        if cid.startswith("F"):
            if c.get("fixes") not in ids:
                errors.append(f"{cid}: an F row needs fixes: the id of the candidate whose fix it rechecks")
            if c.get("status") == "broke":
                regressions.append(f"- {cid} {c.get('title', '')} (fix for {c.get('fixes')})")
        sha = str(c.get("fixed_in", "")).strip()
        if not sha:
            continue
        reruns = [f for f in candidates if str(f.get("id", "")).startswith("F") and f.get("fixes") == cid]
        if len(reruns) < 2:
            errors.append(f"{cid}: fixed in {sha} needs two F rows with fixes={cid}, run on the fix commit: "
                          "the same probe and one neighboring shape (SKILL.md, Verify)")
        elif not any(f.get("reached") == "entry" and f.get("status") in {"held", "broke"} for f in reruns):
            errors.append(f"{cid}: its F rows need one tested at the real entry point")
    for error in errors:
        print(f"error: {error}")
    if not errors:
        print("evidence complete")
    print(f"Reached the real entry point: {reached_entry} of {tested} tested")
    if tested and not reached_entry:
        print("Not run against the app: say so first in the verdict line")
    # The verdict counts only these; the lists below go in the report's Minor and Pre-existing sections.
    print(f"Breaks that count: {len(counted)}")
    for title, rows in (("Fix regressions", regressions), ("Minor (cosmetic)", minor),
                        ("Below the entry point, no caller (accepted risk)", no_route),
                        ("Pre-existing, issue drafted", pre_existing)):
        if rows:
            print(f"{title}: {len(rows)}")
            for row in rows:
                print(row)
    print(f"Fix list: {len(fixes)}")
    for fix in fixes:
        print(fix)
    print(f"Coverage gaps: {len(gaps)}")
    for gap in gaps:
        print(gap)
    for line in msummary:
        print(line)
    return int(bool(errors))


def md_cell(s: str) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def holes_text(c: dict) -> str:
    return "; ".join(f"{h['condition']} ({h['freq']})" for h in c["holes"])


def triage(data: dict) -> str:
    rows = []
    for c in data["candidates"]:
        b, why = bucket(c)
        rows.append((ORDER[b], -HARM[c["harm"]], distance(c), c, b, why))
    rows.sort(key=lambda r: r[:3])
    out = ["| ID | Candidate | Holes that must line up | Harm | Slices | Distance | Bucket | Why |",
           "| --- | --- | --- | --- | ---: | ---: | --- | --- |"]
    for _, _, d, c, b, why in rows:
        out.append(f"| {c['id']} | {md_cell(c['title'])} | {md_cell(holes_text(c))} | {c['harm']} | {layers(c)} | {d} | {b} | {md_cell(why)} |")
    counts = {k: sum(1 for r in rows if r[4] == k) for k in ORDER}
    out.append("")
    out.append(f"{counts['test']} to test, {counts['note']} to note as accepted risk, {counts['skip']} skipped.")
    return "\n".join(out)


VERDICT = {
    ("broke", "same"): "Broke, pre-existing on base",
    ("broke", "differs"): "Broke, new in this change",
    ("broke", "n/a"): "Broke, new code (nothing on base)",
    ("broke-below", "same"): "Broke below the entry point, pre-existing on base",
    ("broke-below", "differs"): "Broke below the entry point, new in this change",
    ("broke-below", "n/a"): "Broke below the entry point, new code",
    ("held", ""): "Held",
    ("inconclusive", ""): "Inconclusive",
    ("untested", ""): "Not tested",
    ("skipped", ""): "Skipped",
}


def verdict(c: dict) -> str:
    s = c.get("status", "untested")
    key = (s, c.get("base", "")) if s in {"broke", "broke-below"} else (s, "")
    return VERDICT.get(key, s)


def results(data: dict) -> str:
    rank = {"broke": 0, "broke-below": 1, "inconclusive": 2, "held": 3, "untested": 4, "skipped": 5}
    cs = sorted(data["candidates"], key=lambda c: (rank.get(c.get("status", "untested"), 9), -HARM[c["harm"]], distance(c)))
    out = ["| ID | What we tried | Result | Reached | Bucket | Odds (holes) | Harm | Who hits it | Evidence |",
           "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for c in cs:
        ev = ", ".join(f"[{Path(e).name}]({e})" for e in c.get("evidence", [])) or "none"
        odds = f"{layers(c)} slice(s): " + ", ".join(h["freq"] for h in c["holes"])
        out.append(f"| {c['id']} | {md_cell(c['title'])} | {verdict(c)} | {c.get('reached', '')} | {bucket(c)[0]} | {odds} | {c['harm']} | {md_cell(c.get('who', ''))} | {ev} |")
    return "\n".join(out)


def q(s: str) -> str:
    return json.dumps(str(s), ensure_ascii=False)


def default_subtitle(c: dict, held: bool) -> str:
    """A fallback only. Write the candidate's own "subtitle": what you found, in about ten words."""
    if held:
        i = c.get("blocked_at")
        layer = c["holes"][i - 1].get("layer", f"slice {i}") if i else "a later slice"
        return f"Held: the {layer.lower()} slice stopped it"
    return f"{layers(c)} holes line up for {c.get('who', 'a user')}"


KIND = {"broke": "Broke", "broke-below": "Broke below the entry point", "held": "Held",
        "inconclusive": "Inconclusive", "untested": "Untested", "skipped": "Untested"}

# One palette for every break-it diagram in a run, never reused for another meaning (references/diagrams.md).
LEGEND = [
    'legend slate "Who starts it, and each defense"',
    'legend amber "Hole that is often open"',
    'legend orange "Hole that is rarely open"',
    'legend mint "Defense that held"',
    'legend red "What the user sees when it breaks"',
]


def draft(data: dict, cid: str) -> str:
    c = next((c for c in data["candidates"] if c["id"] == cid), None)
    if c is None:
        sys.exit(f"no candidate {cid}")
    status = c.get("status", "untested")
    held = status == "held"
    blocked_at = c.get("blocked_at")  # index of the hole that stayed shut, for a held candidate
    lines = [
        f"diagram {q(KIND.get(status, status.title()) + ' · ' + c['id'] + ' · ' + c['title'])} version=1",
        f"subtitle {q(c.get('subtitle') or default_subtitle(c, held))}",
        "",
    ]
    start = "Starts with\n" + c.get("trigger", c.get("who", "a user"))
    lines.append(f"node hazard {q(start)} color=slate")
    prev = "hazard"
    for i, h in enumerate(c["holes"], 1):
        g = f"layer{i}"
        shut = held and blocked_at == i
        color = "mint" if shut else ("amber" if h["freq"] in ("always", "routine", "occasional") else "orange")
        lines.append(f"group {g} {q(h.get('layer', f'Slice {i}'))} color=slate")
        label = h["condition"] + "\n" + ("held" if shut else f"open: {h['freq']}")
        lines.append(f"node hole{i} {q(label)} in={g} color={color}")
        lines.append(f"edge e{i} {prev} -> hole{i}")
        prev = f"hole{i}"
        if shut:
            break
    sees = c.get("user_sees") or c.get("observe", c["harm"])
    if held:
        lines.append(f"node outcome {q('The user sees instead\n' + sees)} color=mint")
    elif status in {"broke", "broke-below"}:
        lines.append(f"node outcome {q(sees + '\n' + 'harm: ' + c['harm'])} color=red")
    else:  # untested or inconclusive: red is only for a break that happened
        lines.append(f"node outcome {q('If it breaks, the user would see\n' + sees + '\n' + 'harm: ' + c['harm'])} color=slate")
    lines.append(f"edge e_out {prev} -> outcome")
    # Always read left to right, wrapping into rows: one layout for every Swiss-cheese diagram, never varied.
    lines += [""] + LEGEND + ["", "layout root flow gap=32 direction=right"]
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    if len(argv) < 3 or argv[1] not in {"triage", "results", "draft", "check", "finish"}:
        print(__doc__)
        return 2
    cmd, path = argv[1], argv[2]
    if cmd == "finish":
        return finish(json.loads(Path(path).read_text()), Path(path).parent.resolve())
    if cmd == "check":
        data = json.loads(Path(path).read_text())
        errs = validate(data)
        for e in errs:
            print(f"error: {e}")
        print(f"{len(data.get('candidates', []))} candidates, {len(errs)} errors")
        return 1 if errs else 0
    data = load(path)
    if cmd == "triage":
        print(triage(data))
    elif cmd == "results":
        print(results(data))
    elif cmd == "draft":
        if len(argv) < 4:
            sys.exit("draft needs a candidate id")
        sys.stdout.write(draft(data, argv[3]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
