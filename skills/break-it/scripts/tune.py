#!/usr/bin/env python3
"""Learn from break-it's mutation corpus: what srcly should change next.

Every gate adds its srcly rows and survivor labels with `cheese.py corpus`. This script reads the corpus and says,
from the labels, which operators find real gaps, which make noise, and which signals tell a real survivor from noise.

    tune.py report [--corpus corpus.jsonl] [--since YYYY-MM-DD] [--source gate|bench] [--srcly <checkout>] [--json]
                   [--where FIELD=VALUE ...] [--by FIELD]
        # --by lang|repo|file_class|fn_shape|change|role (or any row field): one operator table per value, cells
        # under MIN_TRUST labeled survivors marked thin; --where keeps only rows whose field has that value
        # --source gate leads with the srcly pilot block (TASK-0289) read from the gate register, gates.jsonl beside
        # the corpus (--gates, or $BREAK_IT_GATES): gates, items from mutation, accepted tests per reviewer-hour,
        # sweep minutes, digest size and the audit sample; operator-order suggestions are not printed for it
    tune.py seed-bench <bench dir> <out dir> [--corpus corpus.jsonl]
        # add the TASK-0267 replay benchmark's rows (cases.jsonl, labels.jsonl, <out dir>/<case>/*.json) to the
        # corpus as source "bench"; rerunning replaces the rows from that out dir

The corpus defaults to $BREAK_IT_CORPUS, else ~/repos/daily-planning/reference/mutation-corpus/corpus.jsonl.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

DEFAULT_CORPUS = Path.home() / "repos/daily-planning/reference/mutation-corpus/corpus.jsonl"
PILOT_GATES = 10     # the srcly pilot runs on this many code gates (TASK-0289 pilot plan)
NOISE_TARGET = 0.10  # TASK-0267 10x target: at most 1 in 10 survivors a reader sees is noise
MIN_SURVIVORS = 5    # fewer labeled survivors than this and a rate says nothing; the report marks it "few"
MIN_TRUST = 10       # a context slice's operator cell is trusted from this many labeled survivors (TASK-0267 W3.14)
CONTEXT = ("lang", "repo", "file_class", "fn_shape", "change", "role")  # context fields a receipt's meta may carry
# Text that suggests a mutant only reaches a log, span or message: a ranking signal to test against the labels.
SINKISH = re.compile(r"\b(log|logger|logging|warn|warning|span|trace|telemetry|metric|message|msg|detail|hint|"
                     r"outcome|label|reason)\b", re.I)


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def write(path: Path, rows: list[dict]) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    tmp.replace(path)


# ---------- seed from the benchmark ----------

def label_key(case: str, target: str, row: dict) -> str:
    """The benchmark's key for a survivor's label (TASK-0267 bench.py label_key)."""
    return f"{case}|{target}|{row.get('line')}|{row.get('kind')}|{(row.get('new') or '')[:60]}"


def gate_name(path: str | None, fallback: str) -> str:
    """`tasks/TASK-0232/gate-2483/break-it` -> `TASK-0232/gate-2483`, the name cheese.py corpus gives a gate."""
    found = re.search(r"TASK-\d+/gate-\d+", path or "")
    return found.group(0) if found else fallback


def seed_bench(bench: Path, out: Path, corpus: Path) -> None:
    cases = {c["id"]: c for c in load(bench / "cases.jsonl") if "id" in c}
    labels = {l["key"]: l for l in load(bench / "labels.jsonl")}
    home = Path.home() / "repos/daily-planning"
    tag = str(out.resolve().relative_to(home)) if out.resolve().is_relative_to(home) else str(out.resolve())
    new, unlabeled = [], 0
    # A function too big to label whole is labeled on a per-operator sample (labeling/sample.json from the sweep):
    # each sampled row stands for survived/sampled survivors of its operator, and the rest are left out of the
    # label counts rather than counted as unlabeled.
    sample = json.loads((bench / "labeling" / "sample.json").read_text()) if (bench / "labeling" / "sample.json").exists() else {}
    for case_dir in sorted(p for p in out.iterdir() if p.is_dir()):
        case = cases.get(case_dir.name, {})
        for f in sorted(case_dir.glob("*.json")):
            run = json.loads(f.read_text())
            meta, body = run.get("meta", {}), run.get("srcly", {})
            for i, r in enumerate(body.get("rows", [])):
                if r.get("kind") == "control":
                    continue
                # A key may end in |r<row index>: srcly can give twin mutants one key, so each is labeled on its own
                key = label_key(case_dir.name, meta.get("target", ""), r)
                lkey = f"{key}|r{i}" if f"{key}|r{i}" in labels else key
                lab = labels.get(lkey, {}) if r.get("outcome") == "survived" else {}
                book = sample.get(f"{case_dir.name}|{meta.get('target', '')}")
                weight = sampled_out = None
                if book and r.get("outcome") == "survived":
                    picked = [k for k in book["sampled"] if k.split("|")[3] == r.get("kind")]
                    if f"{key}|r{i}" in book["sampled"]:
                        weight = round(book["survived_by_op"].get(r.get("kind"), 1) / max(1, len(picked)), 3)
                    else:
                        sampled_out = True
                unlabeled += r.get("outcome") == "survived" and not lab and not sampled_out
                ctx = meta.get("context") or {}
                new.append({
                    "source": "bench", "bench_out": tag, "gate": gate_name(case.get("gate"), case_dir.name),
                    "pr": case.get("pr"), "repo": case.get("repo", "modeler"), "head": str(case.get("head", ""))[:12],
                    "srcly_commit": (meta.get("srcly") or {}).get("commit"),
                    "receipt": str(f.resolve().relative_to(home)) if f.resolve().is_relative_to(home) else str(f),
                    "id": r.get("id"), "function": r.get("function"), "line": r.get("line"), "kind": r.get("kind"),
                    "origin": r.get("source"), "old": str(r.get("old", ""))[:120], "new": str(r.get("new", ""))[:120],
                    "outcome": r.get("outcome"), "runner": r.get("runner"), "coverage": r.get("coverage"),
                    "tests_run": r.get("tests_run"), "failed_n": len(r.get("failed") or []),
                    "strength": r.get("strength"), "claimed": r.get("claimed"), "tags": r.get("tags"),
                    "rank": r.get("rank"), "lead": r.get("lead"),
                    "label": lab.get("label"), "reason": lab.get("reason"), "recovers": lab.get("recovers"),
                    "confidence": lab.get("confidence"), "by": lab.get("by"),
                    "labels": lab.get("labels"), "agree": lab.get("agree"),
                    **({"label_key": lkey} if lab else {}),
                    "added": (body.get("started") or "")[:10] or None,
                    **{k: ctx.get(k) for k in CONTEXT if k != "repo" and ctx.get(k) is not None},
                    **({"gt_fix": meta["gt"]} if meta.get("gt") else {}),
                    **({"weight": weight} if weight and weight != 1 else {}),
                    **({"sampled_out": True} if sampled_out else {}),
                })
    old = load(corpus)
    kept = [o for o in old if not (o.get("source") == "bench" and o.get("bench_out") == tag)]
    write(corpus, kept + new)
    print(f"{tag}: {len(new)} benchmark rows added to {corpus} ({len(old) - len(kept)} replaced; "
          f"{unlabeled} survivors without a label)")


# ---------- report ----------

def dedupe(rows: list[dict]) -> list[dict]:
    """One reading per mutant per gate. When a gate's own run and a benchmark sweep (or two sweeps) both hold a mutant,
    keep the rows of one receipt: the gate's (cheese.py finish checked its labels), else the latest added. srcly can
    give two mutants one id, so the key holds the line, operator and text too, and twins in one receipt all stay."""
    rank = {"gate": 1, "bench": 0}
    groups = {}
    for i, r in enumerate(rows):
        key = (r.get("gate"), r.get("id"), r.get("line"), r.get("kind"), r.get("old"), r.get("new"))
        groups.setdefault(key, []).append((i, r))
    keep = set()
    for members in groups.values():
        _, win = max(members, key=lambda m: (rank.get(m[1].get("source"), -1), m[0]))
        keep |= {i for i, r in members if r.get("receipt") == win.get("receipt")}
    return [r for i, r in enumerate(rows) if i in keep]


def srcly_order(checkout: Path | None) -> list[str]:
    """srcly's current operator run order, read from its source (mutants.py ORDER), or [] if it can't be read."""
    if not checkout:
        return []
    src = checkout / "server/app/services/mutate/mutants.py"
    try:
        body = re.search(r"^ORDER = \{(.*?)\}", src.read_text(), re.S | re.M).group(1)
    except (OSError, AttributeError):
        return []
    pairs = sorted((int(n), k) for k, n in re.findall(r'"([\w-]+)":\s*(\d+)', body))
    return [k for _, k in pairs if k != "control"]


def rate(n: int, d: int) -> str:
    return f"{n / d:.0%}" if d else "–"


def stats(rows: list[dict], key) -> dict:
    out = defaultdict(Counter)
    for r in rows:
        k = key(r)
        if k is None:
            continue
        c = out[k]
        c["mutants"] += 1
        c[r.get("outcome") or "?"] += 1
        if r.get("outcome") == "survived" and not r.get("sampled_out"):
            c[r.get("label") or "unlabeled"] += r.get("weight", 1) if r.get("label") else 1
            c["labels"] += bool(r.get("label"))  # labels actually given: what the trust thresholds count
    for c in out.values():  # sampled rows carry fractional weights: report whole estimated counts
        for lab in ("real", "equivalent", "noise"):
            if lab in c:
                c[lab] = round(c[lab])
    return out


# ---------- the srcly pilot scoreboard ----------

def fmt(x: float) -> str:
    return f"{round(x, 1):g}"


def pilot_summary(gates: list[dict], rows: list[dict]) -> dict:
    """The pilot's figures from the gate register (cheese.py corpus and register write it) and the corpus's audit
    rows. A figure with no recorded input is None, never zero."""
    pilot = [g for g in gates if g.get("pilot")]
    ran = [g for g in pilot if g.get("status") == "ran"]
    count = lambda status: sum(g.get("status") == status for g in pilot)  # noqa: E731
    known = lambda key, of=ran: [g[key] for g in of if isinstance(g.get(key), (int, float))]  # noqa: E731
    timed = [g for g in ran if isinstance(g.get("reviewer_minutes"), (int, float)) and g["reviewer_minutes"] > 0]
    accepted = sum((g.get("tests_proven") or 0) + (g.get("tests_landed") or 0) for g in timed)
    hours = sum(g["reviewer_minutes"] for g in timed) / 60
    items = known("items_from_mutation")
    digested = [g for g in ran if isinstance(g.get("digest_n"), int) and isinstance(g.get("survivors"), int)]
    audit = [r for r in rows if r.get("audit") is True and r.get("label")]
    pre = [g for g in gates if not g.get("pilot") and g.get("status") == "ran"]
    sweeps, delays = known("sweep_s"), known("gate_delay_min")
    return {
        "gates": len(ran), "of": PILOT_GATES, "skipped": count("skipped"), "abandoned": count("abandoned"),
        "na": count("na"),
        "items": sum(items) if items else None, "items_gates": sum(1 for n in items if n),
        "items_outside_digest": sum(known("items_outside_digest")) if known("items_outside_digest") else None,
        "accepted_tests": accepted if timed else None,
        "tests_proven": sum(g.get("tests_proven") or 0 for g in timed), "tests_landed": sum(g.get("tests_landed") or 0 for g in timed),
        "reviewer_hours": round(hours, 2) if timed else None, "timed_gates": len(timed),
        "tests_per_hour": round(accepted / hours, 2) if timed and hours else None,
        "sweep_min_median": round(statistics.median(sweeps) / 60, 1) if sweeps else None,
        "sweep_min_total": round(sum(sweeps) / 60, 1) if sweeps else None,
        "delay_min_median": round(statistics.median(delays), 1) if delays else None,
        "digest_read_mean": round(statistics.mean(g["digest_n"] for g in digested), 1) if digested else None,
        "survivors_mean": round(statistics.mean(g["survivors"] for g in digested), 1) if digested else None,
        "audit_n": len(audit), "audit_real_rate": (sum(r["label"] == "real" for r in audit) / len(audit)) if audit else None,
        "confirmed_killed": sum(known("confirmed_killed")) if known("confirmed_killed") else None,
        "pre_pilot": {"gates": len(pre), "mutants": sum(g.get("mutants") or 0 for g in pre),
                      "survivors": sum(g.get("survivors") or 0 for g in pre),
                      "sweep_min": round(sum(g.get("sweep_s") or 0 for g in pre) / 60, 1)} if pre else None,
    }


def pilot_block(p: dict) -> list[str]:
    """The block `report --source gate` leads with. Lines whose inputs no gate recorded say so instead of printing 0."""
    skipped = f"{p['skipped']} skipped with a reason, {p['abandoned']} abandoned" + (f", {p['na']} n/a" if p["na"] else "")
    out = [f"srcly pilot: {p['gates']} of {p['of']} gates ({skipped})"]
    if p["items"] is None:
        out.append("Items from mutation: none recorded yet (no gate has a mutation.acted list)")
    else:
        outside = "unknown" if p["items_outside_digest"] is None else p["items_outside_digest"]
        out.append(f"Items from mutation: {p['items']} in {p['items_gates']} gates; {outside} from outside the digest")
    if p["tests_per_hour"] is None:
        out.append("Accepted tests per reviewer-hour: n/a (no gate recorded reviewer_minutes)")
    else:
        out.append(f"Accepted tests per reviewer-hour: {fmt(p['tests_per_hour'])} (proven {p['tests_proven']}, landed "
                   f"{p['tests_landed']}; {fmt(p['reviewer_hours'])} h over {p['timed_gates']} gates)")
    if p["sweep_min_total"] is None:
        out.append("Sweep minutes: no receipts yet")
    else:
        delay = f"{fmt(p['delay_min_median'])} min" if p["delay_min_median"] is not None else "not recorded"
        out.append(f"Sweep minutes: median {fmt(p['sweep_min_median'])}, total {fmt(p['sweep_min_total'])}; gate delay "
                   f"from the reveal: median {delay}")
    if p["digest_read_mean"] is None:
        out.append("Digest: no gate wrote a digest.md yet")
    else:
        audit = f"audit sample real rate {p['audit_real_rate']:.0%} of {p['audit_n']}" if p["audit_n"] else \
            "no audit sample labeled yet"
        out.append(f"Digest: {fmt(p['digest_read_mean'])} survivors per gate read, of {fmt(p['survivors_mean'])}; {audit}")
    if p["confirmed_killed"]:
        out.append(f"Confirm rerun: {p['confirmed_killed']} survivors killed by the wider test run, dropped from triage")
    if p["pre_pilot"]:
        b = p["pre_pilot"]
        out.append(f"Before the pilot (backfilled): {b['gates']} gates, {b['mutants']} mutants, {b['survivors']} "
                   f"survivors, {fmt(b['sweep_min'])} sweep minutes; reviewer minutes were not recorded")
    return out


def report(rows: list[dict], order: list[str], as_json: bool, pilot: dict | None = None) -> str:
    total = stats(rows, lambda r: "all")["all"]
    ops = stats(rows, lambda r: r.get("kind"))
    labeled = total["real"] + total["equivalent"] + total["noise"]
    # Operators ranked by real survivors per mutant: the order that spends a --limit where the gaps are.
    ranked = sorted(ops, key=lambda k: (-(ops[k]["real"] / ops[k]["mutants"]), -ops[k]["real"], k))
    signals = {
        "coverage none (no test ran its lines; a drop-guard's are its body)": lambda r: r.get("coverage") == "none",
        "agent-written (--patch/--replace)": lambda r: r.get("origin") in {"patch", "replace"},
        "text looks like a log, span or message": lambda r: bool(SINKISH.search(f"{r.get('old')} {r.get('new')}")),
        "string-literal or swap-constant": lambda r: r.get("kind") in {"string-literal", "swap-constant"},
        "srcly tagged it low-signal (tags)": lambda r: bool(r.get("tags")),
        "srcly ranked it first (rank 1 to 3)": lambda r: isinstance(r.get("rank"), int) and r["rank"] <= 3,
    }
    surv = [r for r in rows if r.get("outcome") == "survived" and r.get("label")]
    sig = {}
    for name, f in signals.items():
        yes = [r for r in surv if f(r)]
        no = [r for r in surv if not f(r)]
        sig[name] = {
            "with": len(yes), "real_with": sum(r["label"] == "real" for r in yes),
            "noise_with": sum(r["label"] == "noise" for r in yes),
            "without": len(no), "real_without": sum(r["label"] == "real" for r in no),
        }
    noise_words = Counter(w.lower() for r in surv if r["label"] == "noise"
                          for w in re.findall(r"\b(log|logs|warning|span|telemetry|label|message|outcome|hint|metric)\b",
                                              str(r.get("reason", "")), re.I))
    suggestions = []
    if order:
        current = [k for k in order if k in ops]
        # Compare srcly's own operators only; agent-written kinds (replace, patch) have no place in its order.
        proposed = [k for k in ranked if k in current]
        moves = [k for k in proposed if abs(current.index(k) - proposed.index(k)) >= 3 and ops[k]["mutants"] >= 10]
        if moves:
            suggestions.append("Operator order: srcly runs " + ", ".join(current) + "; the corpus ranks "
                               + ", ".join(proposed) + f". Moved three or more places: {', '.join(moves)}.")
    for k in ranked:
        c = ops[k]
        lab = c["real"] + c["equivalent"] + c["noise"]
        if c["mutants"] >= 20 and c["real"] == 0 and not c["unlabeled"]:
            suggestions.append(f"{k}: 0 real survivors in {c['mutants']} mutants; run it last or only on request.")
        if c["labels"] >= MIN_SURVIVORS and c["noise"] / lab > 0.3:
            suggestions.append(f"{k}: {c['noise']} of {lab} labeled survivors are noise ({rate(c['noise'], lab)}); "
                               "find the sink they share (the noise reasons below) and tag or skip it.")
        if c["labels"] >= MIN_SURVIVORS and c["equivalent"] / lab > 0.3:
            suggestions.append(f"{k}: {c['equivalent']} of {lab} labeled survivors are equivalent "
                               f"({rate(c['equivalent'], lab)}); read their reasons for a context srcly can skip.")
    for name, s in sig.items():
        if s["with"] >= MIN_SURVIVORS and s["without"] >= MIN_SURVIVORS:
            a, b = s["real_with"] / s["with"], s["real_without"] / s["without"]
            if abs(a - b) >= 0.2:
                suggestions.append(f"Rank signal '{name}': {rate(s['real_with'], s['with'])} real with it, "
                                   f"{rate(s['real_without'], s['without'])} without; "
                                   + ("rank these survivors higher." if a > b else "rank these survivors lower."))
    mistagged = Counter(t for r in surv if r["label"] == "real" for t in (r.get("tags") or []))
    for tag, n in mistagged.most_common():
        suggestions.append(f"srcly's low-signal tag '{tag}' is on {n} survivor(s) labeled real: narrow that rule.")
    noise_share = total["noise"] / labeled if labeled else 0
    if labeled and noise_share > NOISE_TARGET:
        suggestions.append(f"Noise is {rate(total['noise'], labeled)} of labeled survivors against the "
                           f"{NOISE_TARGET:.0%} target.")
    if total["unlabeled"]:
        suggestions.append(f"{total['unlabeled']} survivors have no label: rates above undercount them.")
    if as_json:
        return json.dumps({"total": total, "operators": ops, "ranked": ranked, "signals": sig,
                           "noise_words": noise_words, "suggestions": [] if pilot is not None else suggestions,
                           **({"pilot": pilot} if pilot is not None else {})}, indent=1, default=dict)

    sources = Counter(r.get("source") for r in rows)
    gates = len({r.get("gate") for r in rows})
    tests = sum(1 for r in rows if r.get("test"))
    props = len({p for r in rows for p in (r.get("properties") or [])})
    out = (["```text", *pilot_block(pilot), "```", ""] if pilot is not None else []) + \
          [f"# Mutation corpus: {len(rows)} mutants from {gates} gate(s) "
           f"({', '.join(f'{n} rows from {s}' for s, n in sources.items())})", "",
           f"- Survivors: {total['survived']} of {total['mutants']}; labeled {labeled}: {total['real']} real, "
           f"{total['equivalent']} equivalent, {total['noise']} noise (noise {rate(total['noise'], labeled)}, "
           f"target {NOISE_TARGET:.0%}); {total['unlabeled']} unlabeled",
           f"- Real survivors per mutant: {rate(total['real'], total['mutants'])}; not a kill: "
           f"{total['not-a-kill']}; timeout: {total['timeout']}",
           f"- Survivors turned into tests proven with --replay: {tests}; properties that killed a mutant: {props}",
           "", "## Operators, by real survivors per mutant", "",
           "| Operator | Mutants | Survived | Real | Equiv. | Noise | Unlabeled | Real per mutant | Noise share |"
           + (" srcly order |" if order else ""),
           "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |" + (" ---: |" if order else "")]
    for k in ranked:
        c = ops[k]
        lab = c["real"] + c["equivalent"] + c["noise"]
        few = " (few)" if c["labels"] < MIN_SURVIVORS else ""
        pos = f" {order.index(k) + 1} |" if order and k in order else (" – |" if order else "")
        out.append(f"| {k} | {c['mutants']} | {c['survived']} | {c['real']} | {c['equivalent']} | {c['noise']} | "
                   f"{c['unlabeled']} | {rate(c['real'], c['mutants'])} | {rate(c['noise'], lab)}{few} |{pos}")
    out += ["", "## Ranking signals among labeled survivors", "",
            "| Signal | Survivors with it | Real | Noise | Survivors without | Real |",
            "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for name, s in sig.items():
        out.append(f"| {name} | {s['with']} | {rate(s['real_with'], s['with'])} | {rate(s['noise_with'], s['with'])} "
                   f"| {s['without']} | {rate(s['real_without'], s['without'])} |")
    if noise_words:
        out += ["", "Words in noise reasons: " + ", ".join(f"{w} {n}" for w, n in noise_words.most_common(8))]
    if pilot is not None:  # the pilot measures first; operator tuning waits for its exit rule (TASK-0289)
        out += ["", "Operator-order suggestions are not printed for gate rows during the srcly pilot."]
        return "\n".join(out)
    out += ["", "## Suggested srcly changes", ""]
    out += [f"- {s}" for s in suggestions] or ["- None: the corpus agrees with srcly's order and filters."]
    return "\n".join(out)


def slices(rows: list[dict], by: str, order: list[str]) -> str:
    """One operator table per value of `by`: the context → operator profile the TASK-0267 operator evals read."""
    vals = Counter(str(r.get(by) if r.get(by) is not None else "(none)") for r in rows)
    ops_all = sorted({r.get("kind") for r in rows if r.get("kind")}, key=lambda k: (order.index(k) if k in order else 99, k))
    out = [f"# Operators by {by}", "", f"Cells: real survivors per mutant, then labeled survivors; a cell with fewer "
           f"than {MIN_TRUST} labeled survivors is thin (·), one with fewer than 10 mutants is empty (blank).", "",
           f"| Operator | " + " | ".join(f"{v} ({n})" for v, n in vals.most_common()) + " |",
           "| --- |" + " ---: |" * len(vals)]
    groups = {v: [r for r in rows if str(r.get(by) if r.get(by) is not None else "(none)") == v] for v in vals}
    for k in ops_all:
        cells = []
        for v, _ in vals.most_common():
            c = stats([r for r in groups[v] if r.get("kind") == k], lambda r: "x").get("x", Counter())
            lab = c["real"] + c["equivalent"] + c["noise"]
            if c["mutants"] < 10:
                cells.append("")
                continue
            n = c["labels"]
            cells.append(f"{rate(c['real'], c['mutants'])} · {n}" + ("" if n >= MIN_TRUST else " ·thin")
                         + (f", noise {rate(c['noise'], lab)}" if n >= MIN_TRUST else ""))
        out.append(f"| {k} | " + " | ".join(cells) + " |")
    for v, _ in vals.most_common():
        out += ["", f"## {by} = {v}", "", report(groups[v], order, False).split("## Ranking signals")[0].split(
            "## Operators, by real survivors per mutant")[-1].strip()]
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    corpus_default = Path(os.environ.get("BREAK_IT_CORPUS") or DEFAULT_CORPUS)
    r = sub.add_parser("report")
    r.add_argument("--corpus", type=Path, default=corpus_default)
    r.add_argument("--since", help="only rows added on or after this date (YYYY-MM-DD)")
    r.add_argument("--source", choices=["gate", "bench"])
    r.add_argument("--srcly", type=Path, default=Path.home() / "repos/srcly",
                   help="srcly checkout whose operator order to compare (default ~/repos/srcly)")
    r.add_argument("--gates", type=Path, help="the gate register for the pilot block (default gates.jsonl beside the "
                   "corpus, or $BREAK_IT_GATES)")
    r.add_argument("--json", action="store_true")
    r.add_argument("--where", action="append", default=[], metavar="FIELD=VALUE",
                   help="keep rows whose FIELD equals VALUE (repeatable; e.g. bench_out=tasks/TASK-0267/opeval/out)")
    r.add_argument("--by", help="one operator table per value of this row field (lang, fn_shape, file_class, ...)")
    s = sub.add_parser("seed-bench")
    s.add_argument("bench", type=Path)
    s.add_argument("out", type=Path)
    s.add_argument("--corpus", type=Path, default=corpus_default)
    a = ap.parse_args()
    if a.cmd == "seed-bench":
        seed_bench(a.bench, a.out, a.corpus)
        return 0
    rows = dedupe(load(a.corpus))
    if a.since:
        rows = [x for x in rows if (x.get("added") or "") >= a.since]
    if a.source:
        rows = [x for x in rows if x.get("source") == a.source]
    for w in a.where:
        field, _, value = w.partition("=")
        rows = [x for x in rows if str(x.get(field)) == value]
    gates = []
    if a.source == "gate":
        gates = load(a.gates or Path(os.environ.get("BREAK_IT_GATES") or a.corpus.parent / "gates.jsonl"))
        if a.since:
            gates = [g for g in gates if (g.get("added") or "") >= a.since]
    pilot = pilot_summary(gates, rows) if a.source == "gate" else None
    if not rows and pilot is not None and gates:
        print(report([], [], False, pilot) if not a.json else json.dumps({"pilot": pilot}, indent=1))
        return 0
    if not rows:
        print(f"no rows in {a.corpus}" + (" for that filter" if a.since or a.source or a.where else ""))
        return 1
    if a.by:
        print(slices(rows, a.by, srcly_order(a.srcly)))
        return 0
    print(report(rows, srcly_order(a.srcly), a.json, pilot))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
