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
        self.assertIsNone(bench_rows["m2"]["label"])


if __name__ == "__main__":
    unittest.main()
