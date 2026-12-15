import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/tune.py"


def row(kind, outcome, label=None, coverage=None, gate="TASK-0001/gate-1"):
    return {"source": "gate", "gate": gate, "id": f"m{kind}{outcome}{label}{coverage}", "kind": kind,
            "outcome": outcome, "label": label, "coverage": coverage, "old": "x", "new": "y", "added": "2026-12-10"}


class TuneTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.corpus = self.dir / "corpus.jsonl"

    def run_tune(self, *args):
        return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)

    def test_report_ranks_operators_and_flags_noise(self):
        rows = [row("negate", "killed") for _ in range(20)]
        rows += [row("regex", "survived", "real", "none") for _ in range(5)]
        rows += [row("string-literal", "survived", "noise") for _ in range(4)]
        rows += [row("string-literal", "survived", "real")]
        rows += [row("string-literal", "survived", None)]
        self.corpus.write_text("".join(json.dumps(r) + "\n" for r in rows))
        proc = self.run_tune("report", "--corpus", self.corpus, "--srcly", self.dir)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = proc.stdout
        self.assertLess(out.index("| regex |"), out.index("| string-literal |"))
        self.assertIn("negate: 0 real survivors in 20 mutants", out)
        self.assertIn("string-literal: 4 of 5 labeled survivors are noise", out)
        self.assertIn("1 survivors have no label", out)
        self.assertIn("Noise is 40% of labeled survivors", out)
        report = json.loads(self.run_tune("report", "--corpus", self.corpus, "--srcly", self.dir, "--json").stdout)
        self.assertEqual(report["ranked"][0], "regex")
        self.assertEqual(self.run_tune("report", "--corpus", self.corpus, "--since", "2027-01-01").returncode, 1)

    def test_tag_on_a_real_survivor_is_flagged(self):
        rows = [{**row("string-literal", "survived", "real"), "tags": ["message"]},
                {**row("string-literal", "survived", "noise"), "tags": ["message"], "id": "m2"}]
        self.corpus.write_text("".join(json.dumps(r) + "\n" for r in rows))
        out = self.run_tune("report", "--corpus", self.corpus, "--srcly", self.dir).stdout
        self.assertIn("low-signal tag 'message' is on 1 survivor(s) labeled real", out)

    def test_seed_bench_labels_survivors_and_replaces_its_rows(self):
        bench, out = self.dir / "bench", self.dir / "bench/out"
        (out / "2483").mkdir(parents=True)
        (bench / "cases.jsonl").write_text(json.dumps(
            {"id": "2483", "pr": 2483, "gate": "tasks/TASK-0232/gate-2483/break-it", "head": "1613bb1bfd"}) + "\n")
        target = "src/a.py:f"
        (bench / "labels.jsonl").write_text(json.dumps(
            {"key": f"2483|{target}|116|drop-guard|False", "label": "real", "reason": "r"}) + "\n")
        receipt = {"meta": {"target": target, "srcly": {"commit": "0325839b"}}, "srcly": {"started": "2026-12-10T1",
                   "rows": [{"kind": "control", "outcome": "killed"},
                            {"id": "m1", "kind": "drop-guard", "line": 116, "new": "False", "outcome": "survived"},
                            {"id": "m2", "kind": "negate", "line": 117, "new": "not x", "outcome": "killed"}]}}
        (out / "2483/f.json").write_text(json.dumps(receipt))
        self.corpus.write_text(json.dumps(row("regex", "killed")) + "\n")
        for _ in range(2):
            proc = self.run_tune("seed-bench", bench, out, "--corpus", self.corpus)
            self.assertEqual(proc.returncode, 0, proc.stderr)
        rows = [json.loads(line) for line in self.corpus.read_text().splitlines()]
        self.assertEqual(len(rows), 3)
        bench_rows = {r["id"]: r for r in rows if r["source"] == "bench"}
        self.assertEqual(bench_rows["m1"]["label"], "real")
        self.assertEqual(bench_rows["m1"]["gate"], "TASK-0232/gate-2483")
        self.assertEqual(bench_rows["m1"]["label_key"], f"2483|{target}|116|drop-guard|False")
        self.assertIsNone(bench_rows["m2"]["label"])
        self.assertNotIn("label_key", bench_rows["m2"])

    def test_report_by_context_slices_and_where_filters(self):
        rows = [{**row("regex", "survived", "real"), "fn_shape": "sql", "id": f"a{i}"} for i in range(10)]
        rows += [{**row("regex", "killed"), "fn_shape": "branchy", "id": f"b{i}"} for i in range(10)]
        rows += [{**row("negate", "killed"), "fn_shape": "branchy", "id": f"c{i}"} for i in range(4)]
        self.corpus.write_text("".join(json.dumps(r) + "\n" for r in rows))
        out = self.run_tune("report", "--corpus", self.corpus, "--srcly", self.dir, "--by", "fn_shape").stdout
        self.assertIn("| branchy (14) | sql (10) |", out)
        self.assertIn("| regex | 0% · 0 ·thin | 100% · 10, noise 0% |", out)
        self.assertIn("| negate |  |  |", out)  # under 10 mutants: no cell
        self.assertIn("## fn_shape = sql", out)
        out = self.run_tune("report", "--corpus", self.corpus, "--srcly", self.dir, "--where", "fn_shape=branchy").stdout
        self.assertIn("Survivors: 0 of 14", out)

    def test_seed_bench_carries_repo_and_context(self):
        bench, out = self.dir / "ev", self.dir / "ev/out"
        (out / "p1-py").mkdir(parents=True)
        (bench / "cases.jsonl").write_text(json.dumps({"id": "p1-py", "pr": 1, "repo": "pyrel", "head": "abc"}) + "\n")
        (bench / "labels.jsonl").write_text(json.dumps({"key": "p1-py|a.py:f|3|regex|x", "label": "noise",
                                                        "labels": [{"by": "fable", "label": "noise"}], "agree": True}) + "\n")
        meta = {"target": "a.py:f", "srcly": {"commit": "c"}, "gt": 9,
                "context": {"lang": "python", "repo": "pyrel", "fn_shape": "sql", "change": "fix"}}
        (out / "p1-py/f.json").write_text(json.dumps({"meta": meta, "srcly": {"rows": [
            {"id": "m1", "kind": "regex", "line": 3, "new": "x", "outcome": "survived"}]}}))
        self.assertEqual(self.run_tune("seed-bench", bench, out, "--corpus", self.corpus).returncode, 0)
        r = json.loads(self.corpus.read_text().splitlines()[0])
        self.assertEqual((r["repo"], r["lang"], r["fn_shape"], r["change"], r["gt_fix"]), ("pyrel", "python", "sql", "fix", 9))
        self.assertTrue(r["agree"])
        self.assertEqual(r["label"], "noise")

    def test_seed_bench_weights_a_sampled_function(self):
        # 4 regex survivors, 2 sampled and labeled real: each stands for 2, the other 2 are neither labeled nor unlabeled
        bench, out = self.dir / "ev", self.dir / "ev/out"
        (out / "p1-py").mkdir(parents=True)
        (bench / "labeling").mkdir()
        (bench / "cases.jsonl").write_text(json.dumps({"id": "p1-py", "pr": 1, "repo": "pyrel"}) + "\n")
        keys = [f"p1-py|a.py:f|{n}|regex|x|r{n}" for n in range(4)]
        (bench / "labels.jsonl").write_text("".join(json.dumps({"key": k, "label": "real"}) + "\n" for k in keys[:2]))
        (bench / "labeling/sample.json").write_text(json.dumps({"p1-py|a.py:f": {"survived_by_op": {"regex": 4},
                                                                                 "sampled": keys[:2]}}))
        rows = [{"id": f"m{n}", "kind": "regex", "line": n, "new": "x", "outcome": "survived"} for n in range(4)]
        (out / "p1-py/f.json").write_text(json.dumps({"meta": {"target": "a.py:f"}, "srcly": {"rows": rows}}))
        self.assertEqual(self.run_tune("seed-bench", bench, out, "--corpus", self.corpus).returncode, 0)
        got = [json.loads(l) for l in self.corpus.read_text().splitlines()]
        self.assertEqual([r.get("weight") for r in got], [2.0, 2.0, None, None])
        self.assertEqual([bool(r.get("sampled_out")) for r in got], [False, False, True, True])
        rep = self.run_tune("report", "--corpus", self.corpus, "--srcly", self.dir).stdout
        self.assertIn("4 real", rep)
        self.assertIn("0 unlabeled", rep)


def gate(name, **kw):
    base = {"gate": name, "pr": 1, "pilot": True, "status": "ran", "added": "2026-12-15", "sweep_s": None, "mutants": None,
            "survivors": None, "digest_n": None, "items_from_mutation": None, "items_outside_digest": None,
            "tests_proven": 0, "tests_landed": 0, "reviewer_minutes": None, "gate_delay_min": None,
            "confirmed_killed": None}
    return {**base, **kw}


class PilotBlockTests(unittest.TestCase):
    """`report --source gate` leads with the srcly pilot block (TASK-0289) and stops printing operator suggestions."""

    setUp = TuneTests.setUp
    run_tune = TuneTests.run_tune

    def write_gates(self, *gates):
        (self.dir / "gates.jsonl").write_text("".join(json.dumps(g) + "\n" for g in gates))

    def test_pilot_block_leads_the_gate_report(self):
        rows = [row("negate", "killed") for _ in range(20)]
        rows += [{**row("regex", "survived", "real", "none"), "id": f"r{i}", "audit": True} for i in range(3)]
        rows += [{**row("regex", "survived", "noise"), "id": "n1", "audit": True}]
        self.corpus.write_text("".join(json.dumps(r) + "\n" for r in rows))
        self.write_gates(
            gate("TASK-1/gate-1", sweep_s=240, mutants=40, survivors=10, digest_n=4, items_from_mutation=2,
                 items_outside_digest=0, tests_proven=2, tests_landed=1, reviewer_minutes=60, gate_delay_min=8),
            gate("TASK-2/gate-2", sweep_s=480, mutants=20, survivors=6, digest_n=2, items_from_mutation=0,
                 items_outside_digest=0, tests_proven=0, tests_landed=1, reviewer_minutes=60, gate_delay_min=10),
            gate("TASK-3/gate-3", status="skipped", reason="docs only"),
            gate("TASK-4/gate-4", status="abandoned", reason="no receipt"),
            gate("TASK-0/gate-0", pilot=False, sweep_s=999, mutants=100, survivors=20, reviewer_minutes=None))
        proc = self.run_tune("report", "--corpus", self.corpus, "--srcly", self.dir, "--source", "gate")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = proc.stdout
        self.assertTrue(out.startswith("```text\nsrcly pilot: 2 of 10 gates (1 skipped with a reason, 1 abandoned)\n"), out[:200])
        self.assertIn("Items from mutation: 2 in 1 gates; 0 from outside the digest", out)
        # 4 accepted tests (3 proven, 1 landed) over 2 reviewer-hours
        self.assertIn("Accepted tests per reviewer-hour: 2 (proven 2, landed 2; 2 h over 2 gates)", out)
        self.assertIn("Sweep minutes: median 6, total 12; gate delay from the reveal: median 9 min", out)
        self.assertIn("Digest: 3 survivors per gate read, of 8; audit sample real rate 75% of 4", out)
        self.assertIn("Before the pilot (backfilled): 1 gates, 100 mutants, 20 survivors, 16.6 sweep minutes", out)
        self.assertLess(out.index("srcly pilot:"), out.index("# Mutation corpus"))
        self.assertLess(out.index("## Operators"), out.index("not printed for gate rows"))
        self.assertNotIn("Suggested srcly changes", out)
        self.assertNotIn("0 real survivors in 20 mutants", out)  # the operator-order suggestions are off for gates
        # the same rows without --source still suggest, with no pilot block
        plain = self.run_tune("report", "--corpus", self.corpus, "--srcly", self.dir).stdout
        self.assertIn("Suggested srcly changes", plain)
        self.assertNotIn("srcly pilot:", plain)
        report = json.loads(self.run_tune("report", "--corpus", self.corpus, "--srcly", self.dir, "--source", "gate",
                                          "--json").stdout)
        self.assertEqual(report["pilot"]["tests_per_hour"], 2.0)
        self.assertEqual(report["suggestions"], [])

    def test_unrecorded_inputs_read_as_unknown_not_zero(self):
        self.corpus.write_text(json.dumps(row("negate", "killed")) + "\n")
        self.write_gates(gate("TASK-1/gate-1"))
        out = self.run_tune("report", "--corpus", self.corpus, "--srcly", self.dir, "--source", "gate").stdout
        self.assertIn("srcly pilot: 1 of 10 gates", out)
        self.assertIn("Items from mutation: none recorded yet", out)
        self.assertIn("Accepted tests per reviewer-hour: n/a (no gate recorded reviewer_minutes)", out)
        self.assertIn("Sweep minutes: no receipts yet", out)
        self.assertIn("Digest: no gate wrote a digest.md yet", out)

    def test_gates_option_and_a_register_with_no_corpus_rows(self):
        self.corpus.write_text("")
        other = self.dir / "elsewhere.jsonl"
        other.write_text(json.dumps(gate("TASK-1/gate-1", status="skipped", reason="lockfile only")) + "\n")
        proc = self.run_tune("report", "--corpus", self.corpus, "--source", "gate", "--gates", other)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("srcly pilot: 0 of 10 gates (1 skipped with a reason, 0 abandoned)", proc.stdout)
        self.assertEqual(self.run_tune("report", "--corpus", self.corpus, "--source", "gate",
                                       "--gates", self.dir / "none.jsonl").returncode, 1)


if __name__ == "__main__":
    unittest.main()
