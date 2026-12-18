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
        proc = subprocess.run([sys.executable, SCRIPT, mode, ledger, *extra], capture_output=True, text=True,
                              env={**os.environ, "BREAK_IT_LOCK_DIR": str(self.run_dir)})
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
    """SKILL.md step 4: srcly receipts, survivor triage, tests proven by srcly, properties that kill."""

    def setUp(self):
        super().setUp()
        (self.run_dir / "changes.json").write_text(json.dumps({"chunks": [
            {"kind": "function", "fileClass": "code", "path": f"server/pkg/{FILE}", "name": "settings_entry",
             "startLine": 109}]}))
        self.write("mut-1.json", receipt([row("m1", "killed", ["tests/test_adapter.py::t_ok"]),
                                          row("m2", "survived"), row("m3", "survived")]))
        (self.run_dir / "test_settings_tail.py").write_text("def test_tail(): ...\n")
        self.mutation = {"changes": "changes.json", "receipts": ["mut-1.json"], "survivors": [
            {"id": "m2", "label": "real", "reason": "a settings entry past the second record", "defense": "C8",
             "test": {"file": "test_settings_tail.py", "receipt": "replay-m2.json"}},
            {"id": "m3", "label": "noise", "reason": "only the span label changes"}]}
        self.write("replay-m2.json", receipt([row("m2", "killed", ["tests/test_settings_tail.py::test_tail"])],
                                             tests=("tests/test_settings_tail.py",)))

    def write(self, name, body):
        (self.run_dir / name).write_text(json.dumps(body))

    def test_proven_test_passes_and_prints_denominator(self):
        self.check(0, "evidence complete", "Mutation: 1 changed function(s), 1 swept; 3 mutants in 1 receipt(s): "
                   "1 killed, 2 survived", "1 real (1 on a defense, 0 not), 0 equivalent, 1 noise",
                   "Tests proven by srcly: 1")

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
        self.check(1, "survivor(s) not triaged: m3")

    def test_proof_receipts_stay_out_of_receipts(self):
        self.mutation["receipts"].append("replay-m2.json")
        self.check(1, "keep proof receipts out of receipts")

    def test_every_survivor_triaged_with_reason(self):
        self.mutation["survivors"].pop()
        self.check(1, "1 survivor(s) not triaged: m3")
        self.mutation["survivors"].append({"id": "m3", "label": "noise", "reason": " "})
        self.check(1, "survivor m3: needs reason")
        self.mutation["survivors"][-1].update(label="fine", reason="x")
        self.check(1, "label must be real, equivalent or noise")
        self.mutation["survivors"][-1].update(id="m1", label="noise")
        self.check(1, "survivor m1: no survived row")
        self.mutation["survivors"][-1] = "m3 is noise"
        self.check(1, "survivors holds 'm3 is noise'")

    def test_real_survivor_says_whether_it_is_on_a_defense(self):
        del self.mutation["survivors"][0]["defense"]
        del self.mutation["survivors"][0]["test"]
        self.check(1, "survivor m2: a real survivor needs defense")
        self.mutation["survivors"][0]["not_defense"] = "the telemetry branch; the change claims nothing there"
        self.check(0, "1 real (0 on a defense, 1 not)")

    def test_agent_written_survivor_is_on_a_defense(self):
        self.write("mut-1.json", receipt([row("m2", "survived", source="replace"), row("m3", "survived")]))
        del self.mutation["survivors"][0]["defense"]
        self.mutation["survivors"][0]["not_defense"] = "x"
        self.check(1, "an agent-written mutant survived")

    def test_uncovered_survivor_is_real_unless_dead(self):
        self.write("mut-1.json", receipt([row("m2", "survived"), row("m3", "survived", coverage="none")]))
        self.check(1, "survivor m3: no test runs this line")
        self.mutation["survivors"][1]["dead_line"] = "only reachable when the gateway is None, which no caller passes"
        self.check(0, "1 with no covering test called not real")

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
        self.check(0, "Tests proven by srcly: 1")

    def test_node_test_failures_name_no_file(self):
        self.write("replay-m2.json", receipt([row("m2", "killed", ["restates the latest settings"])],
                                             tests=("tests/test_settings_tail.py",)))
        self.check(0, "Tests proven by srcly: 1")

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

    def test_real_survivor_on_a_defense_needs_test_or_reason(self):
        del self.mutation["survivors"][0]["test"]
        self.check(1, "survivor m2: a real survivor on defense C8 needs test")
        self.mutation["survivors"][0]["no_test"] = "needs a calendar fixture; settings owner writes it"
        self.check(0, "Tests proven by srcly: 0 (1 real survivor(s) on a defense left without one)")
        self.mutation["survivors"][0]["defense"] = "C99"
        self.check(1, "defense 'C99' is not a candidate id")

    def test_only_real_survivors_get_tests(self):
        self.mutation["survivors"][0]["label"] = "equivalent"
        self.check(1, "a test for a equivalent survivor")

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

    def test_corpus_appends_and_replaces_this_gate(self):
        gate = self.run_dir / "tasks/TASK-0002/gate-42/break-it"
        gate.mkdir(parents=True)
        for f in self.run_dir.iterdir():
            if f.is_file():
                (gate / f.name).write_bytes(f.read_bytes())
        corpus = self.run_dir / "corpus.jsonl"
        corpus.write_text(json.dumps({"source": "bench", "gate": "42", "id": "mold"}) + "\n")
        ledger = gate / "ledger.json"
        ledger.write_text(json.dumps({"candidates": [self.candidate], "mutation": self.mutation}))
        env = {**os.environ, "BREAK_IT_LOCK_DIR": str(self.run_dir), "BREAK_IT_CORPUS": str(corpus),
               "BREAK_IT_WORKSPACE": str(self.run_dir)}
        for options in ([], ["--to", corpus]):
            proc = subprocess.run([sys.executable, SCRIPT, "corpus", ledger, *options], capture_output=True,
                                  text=True, env=env)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        rows = [json.loads(line) for line in corpus.read_text().splitlines()]
        self.assertEqual(len(rows), 4, rows)
        mine = {r["id"]: r for r in rows if r["source"] == "gate"}
        self.assertEqual(mine["m2"]["label"], "real")
        self.assertEqual(mine["m2"]["test"], "test_settings_tail.py")
        self.assertEqual(mine["m2"]["gate"], "TASK-0002/gate-42")
        self.assertEqual(mine["m2"]["pr"], 42)
        self.assertEqual(mine["m2"]["repo"], "calendar")
        self.assertTrue(mine["m2"]["receipt"].startswith("tasks/TASK-0002/gate-42/break-it/"))
        self.assertIsNone(mine["m1"]["label"])
        self.candidate["status"] = "bogus"
        ledger.write_text(json.dumps({"candidates": [self.candidate], "mutation": self.mutation}))
        proc = subprocess.run([sys.executable, SCRIPT, "corpus", ledger, "--to", corpus], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("finish must pass first", proc.stdout)
        proc = subprocess.run([sys.executable, SCRIPT, "corpus", ledger, "--to"], capture_output=True, text=True)
        self.assertIn("--to needs the corpus file", proc.stderr)

    # ---------- the srcly pilot scoreboard: corpus fields, gate register ----------

    def gate_folder(self):
        """The ledger's run folder under tasks/TASK-0002/gate-42/break-it, with a copy of every fixture file."""
        gate = self.run_dir / "tasks/TASK-0002/gate-42/break-it"
        gate.mkdir(parents=True)
        for f in self.run_dir.iterdir():
            if f.is_file():
                (gate / f.name).write_bytes(f.read_bytes())
        return gate

    def corpus_cmd(self, gate, *args, cmd="corpus"):
        ledger = gate / "ledger.json"
        ledger.write_text(json.dumps({"candidates": [self.candidate], "mutation": self.mutation}))
        target = self.run_dir / "corpus.jsonl"
        extra = ["--to", target] if cmd == "corpus" else ["--to", self.run_dir / "gates.jsonl"]
        return subprocess.run([sys.executable, SCRIPT, cmd, ledger, *args, *extra], capture_output=True, text=True,
                              env={**os.environ, "BREAK_IT_LOCK_DIR": str(self.run_dir)})

    def pilot_ledger(self):
        """m2 real with a proven test, m3 noise in the audit sample; the digest lists m2 only; mutation acted on m2."""
        one = receipt([row("m1", "killed", ["tests/test_adapter.py::t_ok"]), row("m2", "survived"),
                       row("m3", "survived", line=300)])
        self.write("mut-1.json", {**one, "changed_lines": [[115, 117]]})
        (self.run_dir / "digest.md").write_text("One gap: `m2` (the settings entry past the second record)\n")
        self.mutation = {**self.mutation, "srcly_commit": "abcdef01", "items_frozen": 4, "reviewer_minutes": 30,
                         "acted": [{"ids": ["m2"], "kind": "proven-test", "item": "test_tail pins the second record",
                                    "in_digest": True, "at": "2025-01-02T09:09:00-05:00"}]}
        self.mutation["survivors"] = [{**self.mutation["survivors"][0]}, {**self.mutation["survivors"][1], "audit": True}]
        (self.run_dir / "review-frozen.md").write_text("Frozen at 2025-01-02T09:00:00-05:00 on 0123456789\n")

    def test_corpus_rows_carry_the_pilot_fields(self):
        self.pilot_ledger()
        gate = self.gate_folder()
        (gate.parent / "review-frozen.md").write_text((self.run_dir / "review-frozen.md").read_text())
        (gate / "review-frozen.md").unlink(missing_ok=True)
        proc = self.corpus_cmd(gate)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        rows = {r["id"]: r for r in map(json.loads, (self.run_dir / "corpus.jsonl").read_text().splitlines())}
        self.assertEqual((rows["m2"]["on_change"], rows["m3"]["on_change"]), (True, False))  # line 116 in, 300 out
        self.assertEqual((rows["m2"]["in_digest"], rows["m3"]["in_digest"]), (True, False))
        self.assertIsNone(rows["m1"]["in_digest"])  # only survivors are in or out of a digest
        self.assertEqual((rows["m2"]["audit"], rows["m3"]["audit"]), (None, True))
        self.assertEqual(rows["m2"]["acted"], "proven-test")
        self.assertIsNone(rows["m3"]["acted"])
        self.assertEqual(rows["m2"]["srcly_commit"], "abcdef01")
        reg = [json.loads(line) for line in (self.run_dir / "gates.jsonl").read_text().splitlines()]
        self.assertEqual(len(reg), 1)
        g = reg[0]
        self.assertEqual((g["gate"], g["pr"], g["status"], g["pilot"]), ("TASK-0002/gate-42", 42, "ran", True))
        self.assertEqual((g["mutants"], g["survivors"], g["digest_n"], g["labeled_n"], g["audit_n"]), (3, 2, 1, 2, 1))
        self.assertEqual((g["items_frozen"], g["items_from_mutation"], g["items_outside_digest"]), (4, 1, 0))
        self.assertEqual((g["tests_proven"], g["tests_landed"], g["reviewer_minutes"]), (1, 0, 30))
        self.assertEqual(g["gate_delay_min"], 9.0)  # frozen 09:00, receipt read 09:09
        self.assertEqual(g["srcly_commit"], "abcdef01")
        self.assertEqual(g["sweep_s"], None)  # the fixture receipt records no total_s: unknown, not zero
        self.assertEqual(self.corpus_cmd(gate).returncode, 0)  # a rerun replaces the gate's row
        self.assertEqual(len((self.run_dir / "gates.jsonl").read_text().splitlines()), 1)

    def test_gate_without_a_digest_leaves_digest_fields_empty(self):
        gate = self.gate_folder()
        self.assertEqual(self.corpus_cmd(gate).returncode, 0)
        rows = {r["id"]: r for r in map(json.loads, (self.run_dir / "corpus.jsonl").read_text().splitlines())}
        self.assertIsNone(rows["m2"]["in_digest"])
        self.assertIsNone(rows["m2"]["on_change"])  # no changed_lines in the receipt
        g = json.loads((self.run_dir / "gates.jsonl").read_text())
        self.assertEqual((g["pilot"], g["digest_n"], g["audit_n"], g["frozen_at"], g["items_from_mutation"]),
                         (False, None, None, None, None))

    def test_an_item_from_a_survivor_outside_the_digest_is_counted(self):
        self.pilot_ledger()
        self.mutation["acted"] = [{"ids": ["m3"], "kind": "review-item", "item": "a span label is pinned"}]
        gate = self.gate_folder()
        self.assertEqual(self.corpus_cmd(gate).returncode, 0)
        g = json.loads((self.run_dir / "gates.jsonl").read_text())
        self.assertEqual((g["items_from_mutation"], g["items_outside_digest"]), (1, 1))
        rows = {r["id"]: r for r in map(json.loads, (self.run_dir / "corpus.jsonl").read_text().splitlines())}
        self.assertEqual(rows["m3"]["acted"], "review-item")

    def test_a_landed_test_for_a_proven_survivor_counts_once(self):
        self.pilot_ledger()
        self.mutation["acted"] = [
            {"ids": ["m2"], "kind": "landed-test", "item": "the author kept test_tail"},
            {"ids": ["m3"], "kind": "landed-test", "item": "the author also pinned the span label"}]
        gate = self.gate_folder()
        self.assertEqual(self.corpus_cmd(gate).returncode, 0)
        g = json.loads((self.run_dir / "gates.jsonl").read_text())
        self.assertEqual((g["tests_proven"], g["tests_landed"]), (1, 1))  # m2's landed test is the proven one

    def test_pilot_fields_are_checked(self):
        self.pilot_ledger()
        self.mutation["acted"] = [{"ids": ["mnope"], "kind": "fixed", "item": ""}]
        self.mutation["srcly_commit"] = "main"
        self.mutation["frozen_at"] = "yesterday"
        self.mutation["reviewer_minutes"] = "half an hour"
        self.mutation["survivors"][1]["audit"] = "yes"
        self.check(1, "srcly_commit 'main' is not a commit SHA", "frozen_at 'yesterday' must be an ISO time",
                   "reviewer_minutes must be a number", "acted[0]: kind must be one of review-item, proven-test",
                   "mnope is not a survivor in the receipts", "acted[0]: item needs", "survivor m3: audit must be true")

    def pilot_with_extra_survivors(self, n):
        """The pilot ledger plus n unlabeled survivors outside the digest (m10, m11, ...)."""
        self.pilot_ledger()
        extra = [row(f"m{10 + i}", "survived", line=300 + i) for i in range(n)]
        one = receipt([row("m1", "killed", ["tests/test_adapter.py::t_ok"]), row("m2", "survived"),
                       row("m3", "survived", line=300), *extra])
        self.write("mut-1.json", {**one, "changed_lines": [[115, 117]]})
        return [f"m{10 + i}" for i in range(n)]

    def test_pilot_gate_leaves_survivors_past_the_audit_sample_unread(self):
        ids = self.pilot_with_extra_survivors(12)
        for mid in ids[:9]:  # with m3, 10 audited outside the digest
            self.mutation["survivors"].append({"id": mid, "label": "noise", "reason": "only a log line", "audit": True})
        self.check(0, "evidence complete", "Pilot gate: 3 survivor(s) outside the digest and audit sample left unread")

    def test_pilot_gate_needs_a_full_audit_sample(self):
        self.pilot_with_extra_survivors(12)
        self.check(1, "the audit sample holds 1 survivor(s) outside the digest; label 10")

    def test_pilot_gate_still_labels_what_the_digest_lists(self):
        self.pilot_ledger()
        self.mutation["survivors"] = self.mutation["survivors"][1:]  # m2 is in digest.md but unlabeled
        self.check(1, "1 survivor(s) not triaged: m2")

    def test_pilot_gate_needs_frozen_review_digest_and_acted(self):
        self.pilot_ledger()
        self.mutation["pilot"] = True
        (self.run_dir / "review-frozen.md").unlink()
        (self.run_dir / "digest.md").unlink()
        del self.mutation["acted"]
        self.check(1, "a pilot gate needs review-frozen.md", "a pilot gate needs acted",
                   "a pilot gate needs digest.md")

    def test_a_survivor_the_wider_run_kills_needs_its_receipt(self):
        self.mutation["survivors"][1] = {"id": "m3", "confirmed": "killed-by-wider"}
        self.check(1, "survivor m3: confirmed needs receipt")
        self.write("wider.json", receipt([row("m3", "killed", ["tests/test_other.py::t"])], tests=("tests/test_other.py",)))
        self.mutation["survivors"][1] = {"id": "m3", "confirmed": "killed-by-wider", "receipt": "wider.json"}
        self.check(0, "Survivors killed by the wider test run, dropped from triage: 1", "1 real (1 on a defense, 0 not)")
        self.write("wider.json", receipt([row("m3", "survived")], tests=("tests/test_other.py",)))
        self.check(1, "no killed row for m3 in wider.json")
        self.write("wider.json", receipt([row("m3", "killed", ["tests/test_other.py::t"])], head="f" * 40,
                                         tests=("tests/test_other.py",)))
        self.check(1, "wider.json ran on ffffffffff, but the sweep ran on 0123456789")
        self.mutation["survivors"][1] = {"id": "m3", "confirmed": "sometimes"}
        self.check(1, "confirmed must be killed-by-wider")

    def test_confirmed_survivors_reach_the_corpus_and_the_register(self):
        self.write("wider.json", receipt([row("m3", "killed", ["tests/test_other.py::t"])], tests=("tests/test_other.py",)))
        self.mutation["survivors"][1] = {"id": "m3", "confirmed": "killed-by-wider", "receipt": "wider.json"}
        gate = self.gate_folder()
        self.assertEqual(self.corpus_cmd(gate).returncode, 0)
        rows = {r["id"]: r for r in map(json.loads, (self.run_dir / "corpus.jsonl").read_text().splitlines())}
        self.assertEqual(rows["m3"]["confirmed"], "killed-by-wider")
        self.assertIsNone(rows["m3"]["label"])
        self.assertEqual(json.loads((self.run_dir / "gates.jsonl").read_text())["confirmed_killed"], 1)

    def test_skipped_gate_is_registered_with_its_reason(self):
        gates = self.run_dir / "gates.jsonl"

        def register(*args):
            return subprocess.run([sys.executable, SCRIPT, "register", *args, "--to", gates], capture_output=True,
                                  text=True, env={**os.environ, "BREAK_IT_LOCK_DIR": str(self.run_dir)})

        proc = register("--gate", "TASK-0003/gate-43", "--skipped", "docs-only change")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        register("--gate", "TASK-0003/gate-43", "--skipped", "docs and config only")  # replaces
        register("--gate", "TASK-0004/gate-44", "--abandoned", "the sweep left no receipt")
        rows = [json.loads(line) for line in gates.read_text().splitlines()]
        self.assertEqual([(r["gate"], r["pr"], r["status"], r["reason"], r["pilot"]) for r in rows],
                         [("TASK-0003/gate-43", 43, "skipped", "docs and config only", True),
                          ("TASK-0004/gate-44", 44, "abandoned", "the sweep left no receipt", True)])
        self.assertIsNone(rows[0]["mutants"])
        for args in (("--gate", "TASK-0003/gate-43"), ("--skipped", "x"), ("--gate", "G/gate-1", "--skipped", " "),
                     ("--gate", "G/gate-1", "--skipped", "a", "--na", "b")):
            self.assertEqual(register(*args).returncode, 1, args)

    def test_register_reads_a_ledger_that_never_finished(self):
        gate = self.gate_folder()
        ledger = gate / "ledger.json"
        ledger.write_text(json.dumps({"candidates": [self.candidate]}))  # no mutation block
        gates = self.run_dir / "gates.jsonl"
        proc = subprocess.run([sys.executable, SCRIPT, "register", ledger, "--receipt", "mut-1.json", "--pre-pilot",
                               "--to", gates], capture_output=True, text=True,
                              env={**os.environ, "BREAK_IT_LOCK_DIR": str(self.run_dir)})
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        g = json.loads(gates.read_text())
        self.assertEqual((g["gate"], g["status"], g["pilot"], g["mutants"], g["survivors"], g["labeled_n"]),
                         ("TASK-0002/gate-42", "ran", False, 3, 2, 0))

    def test_a_sweep_that_was_not_applicable_is_registered_na(self):
        self.write("mut-1.json", receipt([], na="baseline failed: 2 tests"))
        self.mutation["survivors"] = []
        gate = self.gate_folder()
        proc = self.corpus_cmd(gate, cmd="register")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        g = json.loads((self.run_dir / "gates.jsonl").read_text())
        self.assertEqual((g["status"], g["reason"], g["mutants"]), ("na", "baseline failed: 2 tests", 0))

    def test_a_skipped_sweep_registers_as_skipped_through_corpus(self):
        self.mutation = {"skipped": "docs-only change", "changes": "changes.json"}
        (self.run_dir / "changes.json").write_text(json.dumps({"chunks": []}))
        gate = self.gate_folder()
        proc = self.corpus_cmd(gate)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertFalse((self.run_dir / "corpus.jsonl").exists())
        g = json.loads((self.run_dir / "gates.jsonl").read_text())
        self.assertEqual((g["gate"], g["status"], g["reason"], g["pilot"]), ("TASK-0002/gate-42", "skipped", "docs-only change", True))


if __name__ == "__main__":
    unittest.main()
