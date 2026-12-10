import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/cheese.py"


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.run_dir = Path(tmp.name)
        diagram = SCRIPT.parents[1] / "references/boundary-example.draft"
        (self.run_dir / "boundary.draft").write_bytes(diagram.read_bytes())
        self.candidate = {
            "id": "C8", "title": "Settings Apply keeps the draft", "harm": "wrong",
            "holes": [{"condition": "draft edited", "freq": "routine"}],
            "status": "held", "revision": "abc1234", "expected": "West",
            "observed": "West", "reproduce": "Run the draft probe on Settings Apply",
            "evidence": ["head.log"], "reached": "entry", "user_sees": "Settings still reads West",
            "control": {"outcome": "failure-observed", "observed": "draft reverted to East",
                        "evidence": ["control.log"]},
        }
        (self.run_dir / "head.log").write_text("West")
        (self.run_dir / "control.log").write_text("East")

    def check(self, code, *messages, mode="finish"):
        ledger = self.run_dir / "ledger.json"
        ledger.write_text(json.dumps({"candidates": [self.candidate, *getattr(self, "extra", [])]}))
        proc = subprocess.run([sys.executable, SCRIPT, mode, ledger], capture_output=True, text=True)
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        for message in messages:
            self.assertIn(message, proc.stdout)
        if code:
            self.assertNotIn("evidence complete", proc.stdout)

    def test_deleted_evidence_for_either_verdict(self):
        (self.run_dir / "head.log").unlink()
        for status in ("held", "broke"):
            self.candidate.update(status=status, base="differs")
            self.check(1, "C8 evidence", "head.log")

    def test_control_receipt(self):
        self.check(0, "evidence complete")
        (self.run_dir / "control.log").unlink()
        self.check(1, "C8 control evidence", "control.log")
        self.candidate["control"] = "probe would fail"
        self.check(1, "C8", "control receipt")

    def test_import_error(self):
        (self.run_dir / "control.log").write_text("ImportError before the probe ran")
        self.candidate["control"].update(outcome="setup-error", observed="ImportError")
        self.check(1, "C8", "target failure")

    def test_break_with_successful_exit(self):
        output = subprocess.check_output([sys.executable, "-c", "print('East')"], text=True)
        (self.run_dir / "head.log").write_text(output)
        self.candidate.update(status="broke", base="differs", observed=output.strip())
        del self.candidate["control"]
        self.check(1, "C8", "fix")
        self.candidate["fix"] = "keep the draft across Apply; settings owner"
        self.check(0, "evidence complete", "Fix list: 1", "settings owner")

    def test_break_below_the_entry_point(self):
        self.candidate.update(status="broke", base="differs", fix="keep the draft", reached="stack")
        self.check(1, "C8", "broke-below")
        self.candidate.update(status="broke-below", note="needs a running server with Settings")
        self.check(1, "C8", "route")
        self.candidate["route"] = "an admin presses Apply after editing the draft"
        self.check(0, "evidence complete", "Reached the real entry point: 0 of 1", "Not run against the app",
                   "Breaks that count: 1")
        self.candidate["route"] = "none"
        self.check(0, "Breaks that count: 0", "no caller (accepted risk): 1")

    def test_only_real_new_breaks_count(self):
        del self.candidate["control"]
        self.candidate.update(status="broke", base="same")
        self.check(1, "C8", "issue")
        self.candidate["issue"] = "tasks/TASK-0001/jira-draft-settings.md"
        self.check(0, "Breaks that count: 0", "Pre-existing, issue drafted: 1")
        self.candidate["newly_reachable"] = "this change wires Apply to the old draft path"
        self.check(1, "C8", "fix")
        self.candidate.update(fix="keep the draft; settings owner", harm="cosmetic")
        self.check(0, "Breaks that count: 0", "Minor (cosmetic): 1")

    def test_fix_commit_reruns(self):
        del self.candidate["control"]
        self.candidate.update(status="broke", base="differs", fix="keep the draft", fixed_in="def5678")
        self.check(1, "C8", "two F rows")
        rerun = {**self.candidate, "id": "F1", "fixes": "C8", "revision": "def5678", "status": "broke"}
        for key in ("fixed_in", "fix"):
            rerun.pop(key)
        rerun["fix"] = "fix the fix"
        neighbor = {**rerun, "id": "F2", "reached": "stack", "status": "broke-below",
                    "note": "server needed", "route": "none"}
        self.extra = [rerun, neighbor]
        self.check(0, "evidence complete", "Fix regressions: 1", "F1")

    def test_rare_hole_says_why(self):
        self.candidate["holes"] = [{"condition": "click lands on the padding", "freq": "rare"}]
        self.check(1, "C8", "odd action")
        self.candidate["holes"][0]["why"] = "odd action: a builder misses the menu item"
        self.check(0, "evidence complete")

    def test_reasoned_gap(self):
        for status in ("untested", "inconclusive"):
            self.candidate.update(status=status, note="Apply writes shared configuration")
            self.check(0, "evidence complete", "Coverage gaps: 1", "C8", status, self.candidate["note"])
            del self.candidate["note"]
            self.check(1, "C8", "reason")

    def test_historical_status_default(self):
        del self.candidate["status"]
        self.check(0, mode="check")
        self.check(1, "C8", "missing explicit status")

    def test_required_fields(self):
        for field in ("revision", "reproduce", "expected", "observed"):
            with self.subTest(field=field):
                value = self.candidate.pop(field)
                self.check(1, "C8", field)
                self.candidate[field] = value

    def test_artifact_must_be_retained_in_run(self):
        (self.run_dir / "outside").symlink_to(SCRIPT)
        (self.run_dir / "empty").touch()
        for name in ("outside", "empty", ".", str(SCRIPT)):
            with self.subTest(name=name):
                self.candidate["evidence"] = [name]
                self.check(1, "C8 evidence", name)


if __name__ == "__main__":
    unittest.main()
