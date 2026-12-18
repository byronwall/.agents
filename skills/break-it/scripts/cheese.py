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
                                            # survivor triage, proven tests and properties; print breaks that count,
                                            # fix list, gaps and the mutation denominator
    cheese.py corpus ledger.json [--to corpus.jsonl]   # after finish passes: add this gate's srcly rows and triage
                                                        # labels to the mutation corpus (replaces this gate's old rows)
                                                        # and the gate's row to gates.jsonl beside it (the pilot register)
    cheese.py register --gate TASK-NNNN/gate-<pr> --skipped "<reason>" [--to gates.jsonl]
                                            # a gate that did not sweep: one register row with its reason
                                            # (also --abandoned "<reason>" for a sweep with no receipt, --na "<reason>")
    cheese.py register ledger.json [--receipt mut-sweep.json ...] [--pre-pilot] [--to gates.jsonl]
                                            # the register row of a gate from its ledger and receipts, without finish
                                            # passing (backfills gates run before the pilot; --receipt names the sweep
                                            # when the ledger has no mutation block)

See references/example-ledger.json for a worked example.
"""

from __future__ import annotations

import datetime
import json
import os
import re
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


# ---------- srcly receipts, survivor triage, proven tests and properties (SKILL.md step 4) ----------

LABELS = {"real", "equivalent", "noise"}
# A property's seed must be fixed in the file itself (not in a comment), so a rerun tries the same inputs.
FIXED_SEED = re.compile(r"derandomize\s*=\s*True|@seed\(\s*\d+|\bseed\s*[:=]\s*\d+")
PROPERTY_CALL = re.compile(r"@given\(|\bfc\.(?:async)?[Pp]roperty\(")
# The gate register sits beside the corpus unless BREAK_IT_GATES names another file.
DEFAULT_GATES_NAME = "gates.jsonl"
CONFIRMED = {"killed-by-wider"}  # a survivor the wider test run killed: dropped from triage, kept in the corpus
AUDIT_SAMPLE = 10  # a pilot gate labels this many survivors outside its digest, or all of them when fewer remain
# What a survivor produced in the review, strongest last: a review item, a test srcly proved, a test that landed.
ACTED = ("review-item", "proven-test", "landed-test")
REGISTER_STATUS = {"ran", "skipped", "abandoned", "na"}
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


def wider_kill_errors(run: Path, names: object, mid: str, head: str, label: str) -> list[str]:
    """A `confirmed` survivor needs the receipt of the wider rerun, on the sweep's commit, showing the mutant killed."""
    names = [names] if isinstance(names, str) else names
    if not isinstance(names, list) or not names:
        return [f"{label}: confirmed needs receipt, the srcly run with the wider test list that killed it"]
    errors, killed = [], False
    for name in names:
        receipt, errs = read_receipt(run, name, label)
        errors += errs
        if receipt is None:
            continue
        if not same_commit(head_of(receipt), head):
            errors.append(f"{label}: {name} ran on {head_of(receipt)[:10] or 'no commit'}, but the sweep ran on "
                          f"{head[:10] or 'no commit'}")
        killed |= any(mid in row_ids(r) and r.get("outcome") == "killed" for r in mutant_rows(receipt))
    if not errors and not killed:
        errors.append(f"{label}: no killed row for {mid} in {', '.join(map(str, names))}")
    return errors


def parse_time(text: object) -> datetime.datetime | None:
    try:
        when = datetime.datetime.fromisoformat(str(text).strip())
    except ValueError:
        return None
    return when if when.tzinfo else None


def pilot_field_errors(m: dict, run: Path, survivors: dict, head: str) -> list[str]:
    """The pilot's ledger fields: srcly_commit, digest, acted, frozen_at, receipt_read_at,
    items_frozen, reviewer_minutes. All optional, so older ledgers pass; when present they must be well formed."""
    errors = []
    commit = m.get("srcly_commit")
    if commit is not None and not re.fullmatch(r"[0-9a-fA-F]{7,40}", str(commit)):
        errors.append(f"mutation: srcly_commit {commit!r} is not a commit SHA (git rev-parse --short HEAD in srcly)")
    if m.get("digest") is not None:
        errors += artifact_errors(run, [m["digest"]], "mutation digest")
    for key in ("frozen_at", "receipt_read_at"):
        if m.get(key) is not None and parse_time(m[key]) is None:
            errors.append(f"mutation: {key} {m[key]!r} must be an ISO time with its offset, like 2026-12-15T09:30:00-05:00")
    for key in ("items_frozen", "reviewer_minutes"):
        if m.get(key) is not None and (isinstance(m[key], bool) or not isinstance(m[key], (int, float)) or m[key] < 0):
            errors.append(f"mutation: {key} must be a number, not {m[key]!r}")
    acted = m.get("acted")
    if acted is None:
        return errors
    if not isinstance(acted, list):
        return errors + ["mutation: acted must be a list of {ids, kind, item} entries"]
    for i, a in enumerate(acted):
        label = f"acted[{i}]"
        if not isinstance(a, dict):
            errors.append(f"{label}: expected an object, got {a!r}")
            continue
        if a.get("kind") not in ACTED:
            errors.append(f"{label}: kind must be one of {', '.join(ACTED)}")
        ids = a.get("ids")
        if not isinstance(ids, list) or not ids or not all(isinstance(x, str) for x in ids):
            errors.append(f"{label}: ids needs the survivor ids the item came from")
        else:
            errors += [f"{label}: {x} is not a survivor in the receipts" for x in ids if x not in survivors]
        if not str(a.get("item", "")).strip():
            errors.append(f"{label}: item needs the review item, test or fix, in a sentence")
        if a.get("in_digest") not in (None, True, False):
            errors.append(f"{label}: in_digest must be true or false")
        if a.get("at") is not None and parse_time(a["at"]) is None:
            errors.append(f"{label}: at {a['at']!r} must be an ISO time with its offset")
    return errors


def mutation(data: dict, run: Path) -> tuple[list[str], list[str], dict]:
    """Check the ledger's `mutation` section against its srcly receipts. Returns (errors, summary lines, survivor rows
    by id)."""
    m = data.get("mutation")
    if not isinstance(m, dict):
        return ["ledger needs mutation: the srcly changes list, the sweep's receipts and each survivor's triage "
                "(SKILL.md step 4)"], [], {}
    fns, errors = changed_functions(run, m.get("changes"))
    unswept = m.get("unswept") if isinstance(m.get("unswept"), dict) else {}
    if m.get("skipped"):
        if fns:
            errors.append(f"mutation: skipped, but srcly changes lists {len(fns)} changed code function(s); sweep "
                          "them, or name each in unswept with why")
        if m.get("receipts"):
            errors.append("mutation: skipped and receipts both set; keep one")
        return errors, [f"Mutation: not swept: {m['skipped']}"], {}
    names = m.get("receipts")
    if isinstance(names, list) and not names and fns and all(
            str(unswept.get(f"{fn.get('path')}::{fn.get('name')}", "")).strip() for fn in fns):
        # No function could be swept (no srcly runner reaches the package, say), and each one says why.
        reasons = sorted({str(unswept[f"{fn.get('path')}::{fn.get('name')}"]).strip() for fn in fns})
        return errors, [f"Mutation: {len(fns)} changed function(s), none swept: {'; '.join(reasons[:3])}"], {}
    if not isinstance(names, list) or not names:
        return errors + ["mutation: receipts needs the srcly --receipt files of the sweep and the defense mutants"], [], {}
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
    rows = [(n, r) for n, rec in receipts.items() for r in mutant_rows(rec)]
    survivors = {}
    for _, r in rows:
        if r.get("outcome") == "survived":
            survivors.setdefault(str(r.get("id")), r)
    ids = {c.get("id") for c in data.get("candidates", []) if isinstance(c, dict)}
    triage = m.get("survivors") if isinstance(m.get("survivors"), list) else []
    labeled, counts, proven, owed, on_defense, off_defense, quiet_dead = set(), dict.fromkeys(LABELS, 0), 0, 0, 0, 0, 0
    confirmed_n = 0
    errors += pilot_field_errors(m, run, survivors, head)
    for t in triage:
        if not isinstance(t, dict):
            errors.append(f"mutation: survivors holds {t!r}, not an object")
            continue
        mid, label = str(t.get("id", "")), f"survivor {t.get('id')}"
        if mid in labeled:
            errors.append(f"{label}: triaged twice")
        labeled.add(mid)
        row = survivors.get(mid)
        if row is None:
            errors.append(f"{label}: no survived row with this id in the receipts")
        if t.get("audit") not in (None, True, False):
            errors.append(f"{label}: audit must be true (the survivor was in the audit sample) or left out")
        if t.get("confirmed"):
            # The wider test run killed it, so it is not a gap: no label, no test. The proof is the rerun's receipt.
            if t["confirmed"] not in CONFIRMED:
                errors.append(f"{label}: confirmed must be {', '.join(sorted(CONFIRMED))}")
            elif row is not None:
                errors += wider_kill_errors(run, t.get("receipt"), mid, head, label)
                confirmed_n += 1
            continue
        if t.get("label") not in LABELS:
            errors.append(f"{label}: label must be real, equivalent or noise")
            continue
        counts[t["label"]] += 1
        if not str(t.get("reason", "")).strip():
            errors.append(f"{label}: needs reason: for real, the input that tells it apart; for equivalent, why no "
                          "input can; for noise, the only output it changes")
        if row is not None and row.get("coverage") == "none" and t["label"] != "real":
            quiet_dead += 1
            if not str(t.get("dead_line", "")).strip():
                errors.append(f"{label}: no test runs this line, so it is real unless dead_line shows no caller "
                              "reaches it")
        defense = t.get("defense")
        if defense and defense not in ids:
            errors.append(f"{label}: defense {defense!r} is not a candidate id")
        if t["label"] == "real":
            if row is not None and row.get("source") in {"patch", "replace"} and not defense:
                errors.append(f"{label}: an agent-written mutant survived; it was written against a defense, so "
                              "set defense to that candidate")
            if defense:
                on_defense += 1
            elif str(t.get("not_defense", "")).strip():
                off_defense += 1
            else:
                errors.append(f"{label}: a real survivor needs defense (the candidate whose defense it sits in) or "
                              "not_defense (why the change claims nothing there)")
        test = t.get("test")
        if test is not None:
            if t["label"] != "real":
                errors.append(f"{label}: a test for a {t['label']} survivor; only a real one gets a test")
            if not isinstance(test, dict) or not isinstance(test.get("file"), str):
                errors.append(f"{label}: test needs file (the new test, kept in the run folder) and receipt "
                              "(the srcly run that proves it)")
                continue
            errs = artifact_errors(run, [test["file"]], f"{label} test") + \
                kill_errors(run, test.get("receipt"), [mid], test["file"], head, f"{label} test")
            errors += errs
            proven += not errs
        elif t["label"] == "real" and defense:
            owed += 1
            if not str(t.get("no_test", "")).strip():
                errors.append(f"{label}: a real survivor on defense {defense} needs test (proved with srcly) "
                              "or no_test with the reason and who writes it")
    # A pilot gate labels only what its digest lists plus an audit sample; the rest is
    # counted as unread, not refused. It is a pilot gate when it froze its review (frozen_at or review-frozen.md)
    # or sets mutation.pilot.
    unread: list[str] = []
    pilot = bool(m.get("pilot")) or frozen_time(run, m) is not None
    if pilot:
        if frozen_time(run, m) is None:
            errors.append("mutation: a pilot gate needs review-frozen.md (or frozen_at), written with its time "
                          "before the srcly receipt was read")
        if not isinstance(m.get("acted"), list):
            errors.append("mutation: a pilot gate needs acted, the review items mutation added ([] when none)")
        digest = digest_ids(run, m, set(survivors))
        if digest is None:
            errors.append("mutation: a pilot gate needs digest.md listing the id of every survivor the reviewer read")
            digest = set()
        confirmed = {str(t.get("id")) for t in triage if isinstance(t, dict) and t.get("confirmed")}
        audited = {str(t.get("id")) for t in triage if isinstance(t, dict) and t.get("audit") is True}
        missing = sorted((digest | audited) - labeled)
        unread = sorted(set(survivors) - labeled)
        pool = set(survivors) - digest - confirmed
        want = min(AUDIT_SAMPLE, len(pool))
        if len(audited & pool) < want:
            errors.append(f"mutation: the audit sample holds {len(audited & pool)} survivor(s) outside the digest; "
                          f"label {want} chosen with random.Random(<pr number>) and mark each audit: true")
    else:
        missing = sorted(set(survivors) - labeled)
    if missing:
        errors.append(f"mutation: {len(missing)} survivor(s) not triaged: {', '.join(missing[:8])}"
                      f"{' …' if len(missing) > 8 else ''} (real, equivalent or noise, with a reason)")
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
    for _, r in rows:
        outcomes[r.get("outcome")] = outcomes.get(r.get("outcome"), 0) + 1
    summary = [
        f"Mutation: {len(fns)} changed function(s), {len(fns) - sum(1 for fn in fns if not any(swept_by(fn, r) for r in receipts.values()))} swept; "
        f"{len(rows)} mutants in {len(receipts)} receipt(s): {outcomes.get('killed', 0)} killed, "
        f"{outcomes.get('survived', 0)} survived, {outcomes.get('timeout', 0)} timeout, "
        f"{outcomes.get('not-a-kill', 0)} not a kill; {na} N/A run(s)",
        f"Survivors triaged: {counts['real']} real ({on_defense} on a defense, {off_defense} not), "
        f"{counts['equivalent']} equivalent, {counts['noise']} noise; {quiet_dead} with no covering test called "
        "not real",
        f"Tests proven by srcly: {proven} ({owed} real survivor(s) on a defense left without one)",
        f"Properties proven to kill a survivor: {counted} of {len(props)}, killing {len(killing)} mutant(s)",
    ]
    if confirmed_n:
        summary.append(f"Survivors killed by the wider test run, dropped from triage: {confirmed_n}")
    if pilot:
        summary.append(f"Pilot gate: {len(unread)} survivor(s) outside the digest and audit sample left unread")
    return errors, summary, {"rows": rows, "receipts": receipts, "head": head}


def finish(data: dict, run: Path) -> int:
    errors = validate(data)
    merrors, msummary, _ = mutation(data, run)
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


def evidence_path(path: Path) -> str:
    """Use workspace-relative evidence paths when explicitly configured."""
    absolute = path.resolve()
    configured = os.environ.get("BREAK_IT_WORKSPACE")
    if configured:
        workspace = Path(configured).expanduser().resolve()
        if absolute.is_relative_to(workspace):
            return str(absolute.relative_to(workspace))
    return str(absolute)


def gate_of(run: Path, data: dict) -> dict:
    """Which gate a run folder belongs to: from the ledger's target, else from tasks/TASK-NNNN/gate-<pr>/ in its path,
    else the run folder's own path (never a bare folder name, which two runs could share)."""
    target = data.get("target") if isinstance(data.get("target"), dict) else {}
    task = next((p for p in run.parts if re.fullmatch(r"TASK-\d+", p)), None)
    gate = next((p for p in run.parts if re.fullmatch(r"gate-\d+", p)), None)
    pr = target.get("pr") or (int(gate.split("-")[1]) if gate else None)
    fallback = evidence_path(run)
    name = target.get("gate") or ("/".join((task, gate)) if task and gate else fallback)
    return {"gate": name, "pr": pr, "repo": target.get("repo")}


def gates_path(to: Path) -> Path:
    """The gate register: BREAK_IT_GATES, else gates.jsonl beside the corpus file."""
    return Path(os.environ.get("BREAK_IT_GATES") or to.parent / DEFAULT_GATES_NAME)


def repo_of(gate: dict, receipt: dict) -> str | None:
    """Use the ledger's repository or infer it from the receipt checkout."""
    top = Path(str((receipt.get("checkout") or {}).get("top") or "."))
    return gate["repo"] or (re.sub(r"\.worktrees$", "", top.parent.name) if top.parent.name.endswith(".worktrees")
                            else top.name) or None


def digest_ids(run: Path, m: dict, survivors: set[str]) -> set[str] | None:
    """The survivors `<run>/digest.md` (or mutation.digest) lists, by id; None when the gate wrote no digest, so
    whether a survivor was in it is unknown rather than false."""
    path = run / str(m.get("digest") or "digest.md")
    if not path.is_file():
        return None
    text = path.read_text(errors="replace")
    return {sid for sid in survivors if re.search(rf"(?<![0-9A-Za-z]){re.escape(sid)}(?![0-9A-Za-z])", text)}


def in_ranges(line: object, ranges: object) -> bool | None:
    """Whether a mutant's line is inside the function's changed_lines ([[a, b], ...]); None when the receipt has none."""
    if not isinstance(ranges, list) or not isinstance(line, int):
        return None
    return any(isinstance(r, list) and len(r) == 2 and r[0] <= line <= r[1] for r in ranges)


def frozen_time(run: Path, m: dict) -> str | None:
    """When the gate froze its review: mutation.frozen_at, else the first ISO time in review-frozen.md (in the run
    folder or the gate folder above it)."""
    if m.get("frozen_at"):
        return str(m["frozen_at"])
    for folder in (run, run.parent):
        f = folder / "review-frozen.md"
        if f.is_file():
            hit = re.search(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2})?(?:[+-]\d{2}:?\d{2}|Z)", f.read_text(errors="replace"))
            if hit:
                return hit.group(0).replace(" ", "T", 1)
    return None


def pilot_facts(data: dict, run: Path, found: dict) -> dict:
    """What the pilot scoreboard reads from a gate: per-survivor digest, audit, confirm and acted marks, and the
    gate-level counts. Anything the files don't say stays None."""
    m = data.get("mutation") or {}
    surv = {str(r.get("id")) for _, r in found.get("rows", []) if r.get("outcome") == "survived"}
    digest = digest_ids(run, m, surv)
    triage = {str(t.get("id")): t for t in m.get("survivors", []) if isinstance(t, dict)}
    acted = [a for a in m.get("acted", []) if isinstance(a, dict)] if isinstance(m.get("acted"), list) else []
    by_id = {}
    for a in acted:
        kind = a.get("kind")
        for i in a.get("ids", []) if isinstance(a.get("ids"), list) else []:
            if kind in ACTED and ACTED.index(kind) >= ACTED.index(by_id.get(str(i), ACTED[0])):
                by_id[str(i)] = kind
    proven_files = {(t.get("test") or {}).get("file") for t in triage.values() if isinstance(t.get("test"), dict)}
    proven_files.discard(None)
    proven_ids = {i for i, t in triage.items() if isinstance(t.get("test"), dict)}
    landed = [a for a in acted if a.get("kind") == "landed-test" and not proven_ids & set(map(str, a.get("ids") or []))]

    def outside(a: dict) -> bool | None:
        if a.get("in_digest") is not None:
            return not a["in_digest"]
        if digest is None:
            return None
        return not digest & set(map(str, a.get("ids") or []))

    times = sorted(t for t in (parse_time(a.get("at")) for a in acted) if t)
    read_at = m.get("receipt_read_at") or (times[0].isoformat() if times else None)
    frozen = frozen_time(run, m)
    delay = None
    if parse_time(frozen) and parse_time(read_at):
        delay = round((parse_time(read_at) - parse_time(frozen)).total_seconds() / 60, 1)
    labeled = [t for t in triage.values() if t.get("label") in LABELS]
    return {
        "digest": digest, "triage": triage, "by_id": by_id,
        "frozen_at": frozen, "receipt_read_at": read_at, "gate_delay_min": delay,
        "digest_n": len(digest) if digest is not None else None,
        "labeled_n": len(labeled) if triage or surv else None,
        "audit_n": sum(t.get("audit") is True for t in triage.values()) if digest is not None else None,
        "confirmed_killed": sum(bool(t.get("confirmed")) for t in triage.values()),
        "items_from_mutation": len(acted) if isinstance(m.get("acted"), list) else None,
        "items_outside_digest": sum(bool(outside(a)) for a in acted) if isinstance(m.get("acted"), list) else None,
        "tests_proven": len(proven_files), "tests_landed": len(landed),
    }


def gate_register_row(data: dict, run: Path, gate: dict, found: dict, pilot: bool, today: str) -> dict:
    """One register row for a gate that swept. `ran` unless every run was N/A."""
    m = data.get("mutation") or {}
    facts = pilot_facts(data, run, found)
    receipts = found.get("receipts", {})
    rows = found.get("rows", [])
    nas = [str(u.get("na")) for rec in receipts.values() for u in units(rec) if u.get("na")]
    secs = [rec["total_s"] for rec in receipts.values() if isinstance(rec.get("total_s"), (int, float))]
    surv = {str(r.get("id")) for _, r in rows if r.get("outcome") == "survived"}
    status, reason = ("na", nas[0]) if nas and not rows else ("ran", None)
    return {
        "gate": gate["gate"], "pr": gate["pr"], "head": found.get("head", "")[:12],
        "repo": repo_of(gate, next(iter(receipts.values()), {})),
        "srcly": next((rec.get("srcly") for rec in receipts.values()), None),
        "srcly_commit": m.get("srcly_commit"), "pilot": pilot,
        "status": status, "reason": reason,
        "receipts": len(receipts), "na_runs": len(nas),
        "sweep_s": round(sum(secs), 1) if secs else None, "mutants": len(rows), "survivors": len(surv),
        "confirmed_killed": facts["confirmed_killed"], "digest_n": facts["digest_n"],
        "labeled_n": facts["labeled_n"], "audit_n": facts["audit_n"],
        "frozen_at": facts["frozen_at"], "receipt_read_at": facts["receipt_read_at"],
        "gate_delay_min": facts["gate_delay_min"], "items_frozen": m.get("items_frozen"),
        "items_from_mutation": facts["items_from_mutation"], "items_outside_digest": facts["items_outside_digest"],
        "tests_proven": facts["tests_proven"], "tests_landed": facts["tests_landed"],
        "reviewer_minutes": m.get("reviewer_minutes"), "added": today,
    }


def skipped_register_row(gate: dict, status: str, reason: str, pilot: bool, today: str,
                         head: str | None = None, srcly_commit: str | None = None) -> dict:
    blank = ("srcly", "receipts", "na_runs", "sweep_s", "mutants", "survivors", "confirmed_killed", "digest_n",
             "labeled_n", "audit_n", "frozen_at", "receipt_read_at", "gate_delay_min", "items_frozen",
             "items_from_mutation", "items_outside_digest", "tests_proven", "tests_landed", "reviewer_minutes")
    return {"gate": gate["gate"], "pr": gate["pr"], "repo": gate["repo"], "head": (head or "")[:12],
            "srcly_commit": srcly_commit, "pilot": pilot, "status": status, "reason": reason,
            **dict.fromkeys(blank), "added": today}


def write_register(to: Path, row: dict) -> int:
    """Replace the gate's row in the register (a delta re-gate updates its parent's row), under the corpus lock."""
    import fcntl
    import tempfile

    locks = Path(os.environ.get("BREAK_IT_LOCK_DIR") or Path.home() / ".cache/break-it")
    locks.mkdir(parents=True, exist_ok=True)
    with open(locks / (re.sub(r"[^\w.-]", "_", str(to.resolve())) + ".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        old = [json.loads(line) for line in to.read_text().splitlines() if line.strip()] if to.exists() else []
        kept = [o for o in old if o.get("gate") != row["gate"]]
        with tempfile.NamedTemporaryFile("w", dir=to.parent, prefix=".gates-", suffix=".tmp", delete=False) as tmp:
            tmp.write("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in kept + [row]))
        Path(tmp.name).replace(to)
    return len(old) - len(kept)


def corpus(path: str, to: Path) -> int:
    """Add the gate's srcly rows, one per mutant run, with the triage labels, tests and properties, to the corpus, and
    the gate's row to the register. Refuses until finish passes, so the corpus holds only checked labels. Rerunning
    replaces this gate's rows."""
    import contextlib
    import fcntl
    import io
    import tempfile

    data, run = json.loads(Path(path).read_text()), Path(path).parent.resolve()
    with contextlib.redirect_stdout(io.StringIO()) as out:
        failed = finish(data, run)
    if failed:
        print("\n".join(line for line in out.getvalue().splitlines() if line.startswith("error:")))
        print("not added: cheese.py finish must pass first")
        return 1
    if not to.parent.is_dir():
        print(f"error: no corpus folder at {to.parent}; pass --to or set BREAK_IT_CORPUS")
        return 1
    today = datetime.date.today().isoformat()
    gate = gate_of(run, data)
    skipped = (data.get("mutation") or {}).get("skipped")
    if skipped:
        write_register(gates_path(to), skipped_register_row(gate, "skipped", str(skipped), True, today,
                                                            (data.get("target") or {}).get("head") if isinstance(
                                                                data.get("target"), dict) else None,
                                                            data["mutation"].get("srcly_commit")))
        print("not added to the corpus: this gate's mutation sweep was skipped; registered as skipped")
        return 0
    _, _, found = mutation(data, run)
    facts = pilot_facts(data, run, found)
    triage = facts["triage"]
    kills = {}
    for p in data["mutation"].get("properties", []):
        for k in p.get("kills", []):
            kills.setdefault(str(k), []).append(p.get("file"))
    commit = data["mutation"].get("srcly_commit")
    new = []
    for name, rec in found["receipts"].items():
        receipt_doc = rec
        repo = repo_of(gate, receipt_doc)
        receipt = (run / name).resolve()
        for unit, r in unit_rows(rec):
            mid = str(r.get("id"))
            survived = r.get("outcome") == "survived"
            t = triage.get(mid, {}) if survived else {}
            new.append({
                "source": "gate", "gate": gate["gate"], "pr": gate["pr"], "repo": repo,
                "head": head_of(receipt_doc)[:12], "srcly": receipt_doc.get("srcly"),
                "receipt": evidence_path(receipt),
                "id": mid, "function": r.get("function"), "line": r.get("line"), "kind": r.get("kind"),
                "origin": r.get("source"), "old": str(r.get("old", ""))[:120], "new": str(r.get("new", ""))[:120],
                "outcome": r.get("outcome"), "runner": r.get("runner"), "coverage": r.get("coverage"),
                "tests_run": r.get("tests_run"), "failed_n": len(r.get("failed") or []),
                "strength": r.get("strength"), "claimed": r.get("claimed"), "tags": r.get("tags"),
                "rank": r.get("rank"), "lead": r.get("lead"),
                "label": t.get("label"), "reason": t.get("reason"), "defense": t.get("defense"),
                "test": (t.get("test") or {}).get("file"), "properties": kills.get(mid), "added": today,
                # The pilot scoreboard's fields: empty where the files don't say.
                "on_change": in_ranges(r.get("line"), unit.get("changed_lines")),
                "in_digest": (mid in facts["digest"]) if survived and facts["digest"] is not None else None,
                "audit": True if t.get("audit") is True else None,
                "confirmed": t.get("confirmed") or None,
                "acted": facts["by_id"].get(mid), "srcly_commit": commit,
            })
    # Other agents append to the same corpus: hold a lock across read, rewrite and rename.
    locks = Path(os.environ.get("BREAK_IT_LOCK_DIR") or Path.home() / ".cache/break-it")
    locks.mkdir(parents=True, exist_ok=True)
    with open(locks / (re.sub(r"[^\w.-]", "_", str(to.resolve())) + ".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        old = [json.loads(line) for line in to.read_text().splitlines() if line.strip()] if to.exists() else []
        kept = [o for o in old if not (o.get("source") == "gate" and o.get("gate") == gate["gate"])]
        with tempfile.NamedTemporaryFile("w", dir=to.parent, prefix=".corpus-", suffix=".tmp", delete=False) as tmp:
            tmp.write("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in kept + new))
        Path(tmp.name).replace(to)
    pilot = bool(facts["frozen_at"]) or bool(data["mutation"].get("pilot"))
    write_register(gates_path(to), gate_register_row(data, run, gate, found, pilot, today))
    print(f"{gate['gate']}: {len(new)} rows added to {to} ({len(old) - len(kept)} old rows of this gate replaced); "
          f"register row in {gates_path(to)}")
    return 0


def register(argv: list[str]) -> int:
    """`cheese.py register`: a gate's row in the pilot register, without touching the corpus."""
    import argparse

    ap = argparse.ArgumentParser(prog="cheese.py register")
    ap.add_argument("ledger", nargs="?", help="the gate's ledger.json (omit for a gate that never swept)")
    ap.add_argument("--gate", help="TASK-NNNN/gate-<pr> for a gate with no ledger")
    ap.add_argument("--pr", type=int)
    ap.add_argument("--head")
    ap.add_argument("--repo", help="the gate's repository (default: the ledger target or receipt checkout, if available)")
    ap.add_argument("--skipped", metavar="REASON", help="the gate did not sweep: docs-only, config-only, no code function")
    ap.add_argument("--abandoned", metavar="REASON", help="a sweep was started and left no receipt")
    ap.add_argument("--na", metavar="REASON", help="the baseline failed or a control survived, so no verdict means anything")
    ap.add_argument("--receipt", action="append", default=[], help="run-relative sweep receipt, for a ledger with no mutation block")
    ap.add_argument("--pre-pilot", action="store_true", help="a gate run before the pilot (a backfill)")
    ap.add_argument("--to", type=Path, help="the register file (default gates.jsonl beside the corpus)")
    a = ap.parse_args(argv)
    corpus_file = os.environ.get("BREAK_IT_CORPUS")
    register_file = os.environ.get("BREAK_IT_GATES")
    to = a.to or (Path(register_file).expanduser() if register_file else None)
    if to is None:
        if not corpus_file:
            ap.error("pass --to or set BREAK_IT_GATES or BREAK_IT_CORPUS")
        to = gates_path(Path(corpus_file))
    if not to.parent.is_dir():
        print(f"error: no folder at {to.parent}; pass --to or set BREAK_IT_GATES")
        return 1
    today = datetime.date.today().isoformat()
    reasons = [(k, getattr(a, k)) for k in ("skipped", "abandoned", "na") if getattr(a, k)]
    if len(reasons) > 1 or (reasons and any(not str(v).strip() for _, v in reasons)):
        print("error: give one of --skipped, --abandoned, --na, with its reason")
        return 1
    if not a.ledger:
        if not (a.gate and reasons):
            print("error: with no ledger, give --gate TASK-NNNN/gate-<pr> and --skipped, --abandoned or --na with a reason")
            return 1
        pr = a.pr or (int(m.group(1)) if (m := re.search(r"gate-(\d+)", a.gate)) else None)
        gate = {"gate": a.gate, "pr": pr, "repo": a.repo}
        status, reason = reasons[0]
        replaced = write_register(to, skipped_register_row(gate, status, reason, not a.pre_pilot, today, a.head))
        print(f"{a.gate}: registered as {status} in {to}" + (" (replaced its old row)" if replaced else ""))
        return 0
    data, run = json.loads(Path(a.ledger).read_text()), Path(a.ledger).parent.resolve()
    if a.receipt:
        data = {**data, "mutation": {**(data.get("mutation") or {}), "receipts": a.receipt}}
    gate = gate_of(run, data)
    gate = {**gate, **({"gate": a.gate} if a.gate else {}), **({"pr": a.pr} if a.pr else {}), **({"repo": a.repo} if a.repo else {})}
    m = data.get("mutation") or {}
    if reasons or m.get("skipped"):
        status, reason = reasons[0] if reasons else ("skipped", str(m["skipped"]))
        row = skipped_register_row(gate, status, reason, not a.pre_pilot, today,
                                   a.head or ((data.get("target") or {}).get("head") if isinstance(
                                       data.get("target"), dict) else None), m.get("srcly_commit"))
    else:
        errors, _, found = mutation(data, run)
        if not found:
            print("error: no sweep receipts to read; pass --receipt, or --abandoned with a reason")
            return 1
        row = gate_register_row(data, run, gate, found, False, today)
        row["pilot"] = (not a.pre_pilot) and (bool(row["frozen_at"]) or bool(m.get("pilot")))
        if errors:
            print(f"note: finish would report {len(errors)} error(s); the register row uses what the files hold")
    replaced = write_register(to, row)
    print(f"{gate['gate']}: registered as {row['status']} in {to}" + (" (replaced its old row)" if replaced else ""))
    return 0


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
    if len(argv) >= 2 and argv[1] == "register":
        return register(argv[2:])
    if len(argv) < 3 or argv[1] not in {"triage", "results", "draft", "check", "finish", "corpus"}:
        print(__doc__)
        return 2
    cmd, path = argv[1], argv[2]
    if cmd == "corpus":
        if "--to" in argv and argv.index("--to") + 1 >= len(argv):
            sys.exit("--to needs the corpus file")
        destination = argv[argv.index("--to") + 1] if "--to" in argv else os.environ.get("BREAK_IT_CORPUS")
        if not destination:
            sys.exit("pass --to or set BREAK_IT_CORPUS")
        return corpus(path, Path(destination))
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
