import json
import os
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
        (self.run_dir / "changes.json").write_text(json.dumps({"chunks": [
            {"kind": "function", "fileClass": "test", "path": "tests/test_adapter.py", "name": "t", "startLine": 1}]}))
        self.mutation = {"skipped": "fixture: the change has no function to sweep", "changes": "changes.json"}

    def check(self, code, *messages, mode="finish", extra=()):
        ledger = self.run_dir / "ledger.json"
        ledger.write_text(json.dumps({"candidates": [self.candidate, *getattr(self, "extra", [])],
                                      **({"mutation": self.mutation} if self.mutation is not None else {})}))
        proc = subprocess.run([sys.executable, SCRIPT, mode, ledger, *extra], capture_output=True, text=True)
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        self.last = proc.stdout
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
        self.candidate["issue"] = "tasks/TASK-0001/draft-calendar-issue.md"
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


HEAD = "0123456789abcdef0123456789abcdef01234567"
FILE = "src/adapter.py"


def receipt(rows, tests=("tests/test_adapter.py",), control="killed", na=None, head=HEAD, lines=(109, 119)):
    """A srcly --receipt in schema 1, cut to the fields cheese.py reads."""
    counts = {k: sum(r["outcome"] == k for r in rows) for k in ("killed", "survived", "timeout", "not-a-kill")}
    body = {"schema": 1, "srcly": "1.20.0", "command": ["pytest"], "started": "2025-01-01T16:00:00-0500",
            "checkout": {"top": "/r/calendar.worktrees/review-42", "head": head, "dirty": False},
            "file": FILE, "symbol": "settings_entry@109", "lines": list(lines), "counts": counts,
            "tests": list(tests), "control": {"kind": "control", "outcome": control},
            "rows": [{"kind": "control", "id": "mctl", "outcome": control}, *rows]}
    if na:
        body = {**body, "na": na, "rows": [], "counts": dict.fromkeys(counts, 0)}
    return body


def row(mid, outcome, failed=(), kind="drop-guard", **extra):
    return {"id": mid, "kind": kind, "line": 116, "old": "remote", "new": "remote[:2]", "outcome": outcome,
            "failed": list(failed), "source": "srcly", "function": "settings_entry", **extra}


PROPERTY = "@settings(derandomize=True, max_examples=200)\n@given(remote=logs)\ndef test_p(remote):\n" \
           "    assert stored_model_settings(remote + edit(remote)) == stored_model_settings(remote)\n"


class MutationTests(ReceiptTests):
    """SKILL.md step 4: srcly receipts, changed-line survivors, landed tests, properties that kill."""

    def setUp(self):
        super().setUp()
        (self.run_dir / "changes.json").write_text(json.dumps({"chunks": [
            {"kind": "function", "fileClass": "code", "path": f"server/pkg/{FILE}", "name": "settings_entry",
             "startLine": 109}]}))
        self.write("mut-1.json", receipt([row("m1", "killed", ["tests/test_adapter.py::t_ok"]),
                                          row("m2", "survived"), row("m3", "survived")]))
        (self.run_dir / "test_settings_tail.py").write_text("def test_tail(): ...\n")
        self.mutation = {"changes": "changes.json", "receipts": ["mut-1.json"], "survivors": [
            {"id": "m2", "test": {"file": "test_settings_tail.py", "receipt": "replay-m2.json", "commit": "abc1234"}},
            {"id": "m3", "why": "only the span label changes"}]}
        self.write("replay-m2.json", receipt([row("m2", "killed", ["tests/test_settings_tail.py::test_tail"])],
                                             tests=("tests/test_settings_tail.py",)))

    def write(self, name, body):
        (self.run_dir / name).write_text(json.dumps(body))

    def test_proven_test_passes_and_prints_denominator(self):
        self.check(0, "evidence complete", "Mutation: 1 changed function(s), 1 swept; 3 mutants in 1 receipt(s): "
                   "1 killed, 2 survived", "2; 1 killed by a test in the pull request, 0 by a test left out of it, "
                   "1 explained")

    def test_mutation_section_required(self):
        self.mutation = None
        self.check(1, "ledger needs mutation")
        self.mutation = {"skipped": "docs-only change", "changes": "changes.json"}
        self.check(1, "skipped, but srcly changes lists 1 changed code function")
        del self.mutation["changes"]
        self.check(1, "changes needs the saved")

    def test_every_changed_function_swept_or_explained(self):
        self.write("mut-1.json", receipt([row("m2", "survived"), row("m3", "survived")], lines=(200, 220)))
        self.check(1, "changed function server/pkg/src/adapter.py::settings_entry has no receipt")
        self.mutation["unswept"] = {"server/pkg/src/adapter.py::settings_entry": "over the cap of 15"}
        self.check(0, "1 changed function(s), 0 swept")

    def test_no_receipts_when_every_changed_function_is_unswept(self):
        self.mutation = {"changes": "changes.json", "receipts": [],
                         "unswept": {"server/pkg/src/adapter.py::settings_entry": "no srcly runner reaches it"}}
        self.check(0, "1 changed function(s), none swept: no srcly runner reaches it")
        self.mutation["unswept"] = {}
        self.check(1, "receipts needs the srcly --receipt files")

    def test_functions_outside_changed_paths_are_ignored(self):
        (self.run_dir / "changes.json").write_text(json.dumps({
            "changedPaths": {"rows": [{"path": f"server/pkg/{FILE}"}]},
            "chunks": [{"kind": "function", "fileClass": "code", "path": f"server/pkg/{FILE}", "name": "settings_entry",
                        "startLine": 109},
                       {"kind": "function", "fileClass": "code", "path": "server/pkg/src/merged_in.py", "name": "g",
                        "startLine": 5}]}))
        self.check(0, "1 changed function(s), 1 swept")

    def test_receipts_on_one_commit(self):
        self.write("mut-2.json", receipt([row("m4", "killed", ["tests/test_adapter.py::t"])], head="abcdef1234"))
        self.mutation["receipts"].append("mut-2.json")
        self.check(1, "the receipts ran on 2 commits")

    def test_a_later_receipt_cannot_erase_a_survivor(self):
        self.write("mut-2.json", receipt([row("m2", "killed", ["tests/test_adapter.py::t"]),
                                          row("m3", "killed", ["tests/test_adapter.py::t"])]))
        self.mutation["receipts"].append("mut-2.json")
        self.mutation["survivors"].pop()
        self.check(1, "with no test or why: m3")

    def test_proof_receipts_stay_out_of_receipts(self):
        self.mutation["receipts"].append("replay-m2.json")
        self.check(1, "keep proof receipts out of receipts")

    def test_test_claim_needs_proof_receipt(self):
        (self.run_dir / "replay-m2.json").unlink()
        self.check(1, "survivor m2 test", "replay-m2.json")
        del self.mutation["survivors"][0]["test"]["receipt"]
        self.check(1, "needs receipt")

    def test_proof_must_kill_with_the_new_test(self):
        self.write("replay-m2.json", receipt([row("m2", "survived")], tests=("tests/test_settings_tail.py",)))
        self.check(1, "mutant m2 survived", "must kill it")
        self.write("replay-m2.json", receipt([row("m2", "killed", ["tests/test_adapter.py::t_other"])],
                                             tests=("tests/test_settings_tail.py", "tests/test_adapter.py")))
        self.check(1, "not by test_settings_tail.py")
        self.write("replay-m2.json", receipt([row("m9", "killed", ["tests/test_settings_tail.py::test_tail"])],
                                             tests=("tests/test_settings_tail.py",)))
        self.check(1, "no row for mutant m2")
        self.write("replay-m2.json", receipt([row("m9", "killed", ["tests/test_settings_tail.py::test_tail"],
                                                  replay="m2")], tests=("tests/test_settings_tail.py",)))
        self.check(0, "1 killed by a test in the pull request")

    def test_node_test_failures_name_no_file(self):
        self.write("replay-m2.json", receipt([row("m2", "killed", ["restates the latest settings"])],
                                             tests=("tests/test_settings_tail.py",)))
        self.check(0, "1 killed by a test in the pull request")

    def test_proof_must_pass_baseline_and_kill_control(self):
        self.write("replay-m2.json", receipt([], tests=("tests/test_settings_tail.py",), na="the baseline failed"))
        self.check(1, "is N/A", "pass on the original")
        self.write("replay-m2.json", receipt([row("m2", "killed", ["tests/test_settings_tail.py::test_tail"])],
                                             tests=("tests/test_settings_tail.py",), control="survived"))
        self.check(1, "in replay-m2.json was not killed")

    def test_proof_on_another_commit(self):
        self.write("replay-m2.json", receipt([row("m2", "killed", ["tests/test_settings_tail.py::test_tail"])],
                                             tests=("tests/test_settings_tail.py",), head="abcdef1234"))
        self.check(1, "ran on abcdef1234")

    def test_receipt_must_be_srcly_json(self):
        (self.run_dir / "mut-1.json").write_text("killed 3 of 3")
        self.check(1, "not a srcly JSON receipt")
        self.write("mut-1.json", {"schema": 1, "rows": []})
        self.check(1, "lacks srcly")
        forged = receipt([row("m2", "survived"), row("m3", "survived")])
        forged["rows"][1]["outcome"] = "killed"
        self.write("mut-1.json", forged)
        self.check(1, "do not match its rows")
        self.write("mut-1.json", {**receipt([]), "rows": None})
        self.check(1, "survivor m2: no survived row")

    def test_property_must_kill_a_survivor_with_fixed_seed(self):
        (self.run_dir / "prop_settings.py").write_text(PROPERTY.replace("derandomize=True, ", ""))
        prop = {"claim": "newer settings keys win (docstring)", "file": "prop_settings.py", "kills": ["m2"],
                "receipt": "prop-m2.json", "oracle": "stored_model_settings"}
        self.mutation["properties"] = [prop]
        self.write("prop-m2.json", receipt([row("m2", "killed", ["tests/prop_settings.py::test_p"]),
                                            row("m1", "killed", ["tests/prop_settings.py::test_p"])],
                                           tests=("tests/prop_settings.py",)))
        self.check(1, "no fixed seed")
        (self.run_dir / "prop_settings.py").write_text("# derandomize=True\n" + PROPERTY.replace("derandomize=True, ", ""))
        self.check(1, "no fixed seed")
        (self.run_dir / "prop_settings.py").write_text(PROPERTY)
        self.check(0, "Properties proven to kill a survivor: 1 of 1, killing 1 mutant(s)")
        prop["kills"] = ["m1"]
        self.check(1, "counts only when it kills a mutant the sweep left alive")
        prop["kills"] = ["m2", "m1"]
        prop["oracle"] = "settings_entry"
        self.check(1, "oracle must name the reader")
        prop["oracle"] = "stored_model_settings"
        (self.run_dir / "prop_settings.py").write_text("SEED = 1  # seed: 1\nfc.assert(prop, { seed: 42 })\n"
                                                       "assert stored_model_settings(x)\n")
        self.check(1, "no @given( or fc.property(")
        (self.run_dir / "prop_settings.py").write_text(
            "fc.assert(fc.property(logs, (r) => stored_model_settings(r)), { seed: 42, numRuns: 200 })\n")
        self.check(0, "killing 2 mutant(s)")

    def test_whole_diff_receipt_from_srcly_changed(self):
        one = receipt([row("m1", "killed", ["tests/test_adapter.py::t_ok"]), row("m2", "survived"),
                       row("m3", "survived")])
        whole = {k: one[k] for k in ("schema", "srcly", "command", "started", "checkout", "tests", "counts")}
        whole["changed"] = {"skipped": [{"file": "src/other.py", "symbol": "big", "why": "over --max-functions 1"}]}
        whole["functions"] = [{k: one[k] for k in ("file", "symbol", "lines", "control", "rows", "counts")}]
        self.write("mut-1.json", whole)
        self.check(0, "1 changed function(s), 1 swept; 3 mutants")
        (self.run_dir / "changes.json").write_text(json.dumps({"chunks": [
            {"kind": "function", "fileClass": "code", "path": f"server/pkg/{FILE}", "name": "settings_entry",
             "startLine": 109},
            {"kind": "function", "fileClass": "code", "path": "server/pkg/src/other.py", "name": "big",
             "startLine": 5},
            {"kind": "function", "fileClass": "code", "path": "server/pkg/src/third.py", "name": "f", "startLine": 1}]}))
        self.check(1, "changed function server/pkg/src/third.py::f has no receipt")
        self.assertNotIn("other.py::big has no receipt", self.last)
        proof = receipt([row("m2", "killed", ["tests/test_settings_tail.py::test_tail"])],
                        tests=("tests/test_settings_tail.py",), control="survived")
        whole_proof = {**{k: proof[k] for k in ("schema", "srcly", "command", "started", "checkout", "tests",
                                                 "counts")},
                       "functions": [{k: proof[k] for k in ("file", "symbol", "lines", "control", "rows")}]}
        self.write("replay-m2.json", whole_proof)
        self.check(1, "the control of settings_entry@109 in replay-m2.json was not killed")

    def test_every_changed_line_survivor_gets_a_test_or_a_why(self):
        self.mutation["survivors"].pop()
        self.check(1, "1 survivor(s) on changed lines with no test or why: m3")
        self.mutation["survivors"].append({"id": "m3", "why": " "})
        self.check(1, "survivor m3: needs test")
        self.mutation["survivors"][-1] = {"id": "m1", "why": "x"}
        self.check(1, "survivor m1: no survived row for m1")
        self.mutation["survivors"][-1] = "m3 is noise"
        self.check(1, "survivors holds 'm3 is noise'")

    def test_only_changed_lines_and_defense_mutants_need_an_answer(self):
        rows = [row("m2", "survived"), row("m3", "survived", line=300)]
        self.mutation["survivors"].pop()
        self.write("mut-1.json", {**receipt(rows), "changed_lines": [[115, 117]]})
        self.check(0, "Survivors to answer (changed lines and defense mutants): 1; 1 killed by a test in the pull "
                   "request", "1 on lines the change does not touch, not read")
        rows[1]["source"] = "replace"
        self.write("mut-1.json", {**receipt(rows), "changed_lines": [[115, 117]]})
        self.check(1, "no test or why: m3")

    def test_one_test_answers_several_mutants_of_a_statement(self):
        first = self.mutation["survivors"][0]
        del first["id"]
        first["ids"] = ["m2", "m3"]
        self.check(1, "m3 is listed twice", "no row for mutant m3")
        self.mutation["survivors"].pop()
        self.write("replay-m2.json", receipt([row(m, "killed", ["tests/test_settings_tail.py::test_tail"])
                                              for m in ("m2", "m3")], tests=("tests/test_settings_tail.py",)))
        self.check(0, "2; 2 killed by a test in the pull request")

    def test_a_proven_test_must_be_in_the_pull_request(self):
        test = self.mutation["survivors"][0]["test"]
        del test["commit"]
        self.check(1, "survivor m2 test: needs commit")
        test["not_landed"] = "the pull request belongs to another author; left as a suggestion"
        self.check(0, "0 killed by a test in the pull request, 1 by a test left out of it")
        del test["not_landed"]
        repo = self.run_dir / "repo"
        repo.mkdir()

        def git(*args):
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            return subprocess.check_output(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@example.com",
                                            *args], text=True, env=env).strip()

        git("init", "-q")
        for name in ("other.py", "test_settings_tail.py"):
            (repo / name).write_text("x\n")
            git("add", name)
            git("commit", "-qm", name)
        body = receipt([row("m2", "survived"), row("m3", "survived")])
        body["checkout"]["top"] = str(repo)
        self.write("mut-1.json", body)
        test["commit"] = git("rev-parse", "HEAD~1")
        self.check(1, "does not touch test_settings_tail.py")
        test["commit"] = "0" * 40
        self.check(1, "is not in")
        test["commit"] = git("rev-parse", "HEAD")
        self.check(0, "1 killed by a test in the pull request")


if __name__ == "__main__":
    unittest.main()
