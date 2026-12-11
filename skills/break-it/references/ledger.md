# The ledger and the Swiss-cheese rule

The ledger (`ledger.json` in the run folder) is the one record of every candidate: its holes, its harm, its bucket, and once tested, its result and evidence. `scripts/cheese.py` reads it to bucket candidates, build the results table and draw each candidate's diagram, so the report, the diagrams and the triage never disagree.

An illustrative example in the work-in-progress format is in [example-ledger.json](example-ledger.json).

## Fields

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | yes | `C1`, `C2` … stable for the run; `X1` … for Codex's candidates; `F1` … for reruns on a fix commit |
| `title` | yes | The story in one line: who does what, and what goes wrong |
| `who` | yes in practice | The real person and workflow that would hit it |
| `trigger` | no | What starts it, for the diagram's first box (defaults to `who`) |
| `holes` | yes | Ordered list of `{layer, condition, freq, why?}`; `why` is expected for `rare` and `contrived`. A layer outside the change (a proxy, a browser rule) is named as such: `"layer": "Browser CORS (outside this change)"` |
| `harm` | yes | One of the harm ladder below |
| `observe` | yes in practice | Where and how the tester checks for the failure |
| `user_sees` | for held, broke | What the person in `who` sees, in their words: when it breaks ("the page shows only 'Failed to load'"), or for `held`, what they see instead. Fills the last box of the diagram |
| `hypothesis` | when tested | "With X and Y, Z happens, visible as W" |
| `status` | no | `untested` (default), `held`, `broke`, `broke-below` (failed only below the real entry point), `inconclusive`, `skipped` |
| `reached` | for held, broke | Where it was exercised: `entry` (the real entry point: a click, a request to a running server, the real CLI), `stack` (the real code path in-process) or `unit` (one function). A `broke` must be `entry` |
| `blocked_at` | for held | 1-based index of the hole that stayed shut, for the diagram |
| `base` | for broke, broke-below | `same` (pre-existing), `differs` (new in this change), `n/a` (the code is new, so there is nothing on base to run) |
| `evidence` | for held, broke | Paths in the run folder (or `path:line` in the repo) |
| `control` | for held | How you showed the probe can fail |
| `bucket`, `bucket_reason` | no | Manual override; say why |
| `subtitle` | for diagrams | What you found, about ten words |
| `fix` | for a new break | For a `broke` with `base: differs` or `n/a` (or `newly_reachable`) and harm worse than `cosmetic`: what closes it and who owns it. `cheese.py finish` prints these as the fix list |
| `route` | for broke-below | The real caller or actor that reaches the hole from the entry point. `"none"` makes the row accepted risk: it leaves the break count |
| `newly_reachable` | no | For `base: same`: how this change opens the route to a hole that was already there. The row then counts as new and needs `fix` |
| `issue` | for a pre-existing break | For `base: same` without `newly_reachable` and harm worse than `cosmetic`: the drafted issue's path in the task folder, or its tracker key |
| `fixed_in` | once a fix lands | The fix commit. Needs two `F` rows naming this candidate in `fixes`, one at the entry point |
| `fixes` | for an `F` row | The id of the candidate whose fix this row rechecks; `revision` is the fix commit |
| `note` | no | Anything else the reader needs; for `broke-below`, what reaching the entry point would take; code references for the holes |

## Final receipts

Run `cheese.py finish ledger.json` before reporting. The fields above also serve historical ledgers and work in progress (`cheese.py check`). At finish, every candidate needs an explicit status. Use `untested` for a deliberate skip and `inconclusive` for an attempt that could not settle the claim. Put the reason in `note`, for example “Settings Apply would write shared configuration.” Both appear under coverage gaps.

For `held` and `broke`, add these fields directly to the candidate. Give reproduction instructions for the tested commit, including working directory, setup, command or manual actions, and how to repeat the control if used. Keep each evidence path relative to the ledger and retain every named file. A probe, log or capture is sufficient for a nonvisual check.

```json
{
  "revision": "abc1234",
  "reproduce": "From the checkout root run python /path/to/run/probe.py. Repeat with --drop-draft to simulate remount losing the draft.",
  "expected": "The edited field still reads West after the poll.",
  "observed": "The Settings field read West after the poll.",
  "evidence": ["probe.py", "head.log"],
  "control": {
    "outcome": "failure-observed",
    "observed": "With --drop-draft the same field reverted to East after the poll.",
    "evidence": ["control.log"]
  }
}
```

Only `held` needs the control object. Record `failure-observed` only when the same probe reached its observation point and detected the target failure. An import error or failed setup leaves the result inconclusive. For a break, describe the bad behavior at the real entry point and keep the existing `base` comparison. A probe can print the bad value and exit zero. The validator checks receipt structure and file availability. The agent interprets their contents.

## Mutation

The ledger's top-level `mutation` object holds the srcly evidence from step 4. `cheese.py finish` refuses a ledger without it, and `cheese.py corpus` copies it into the mutation corpus once finish passes.

```json
"mutation": {
  "changes": "changes.json",
  "receipts": ["mut-1.json", "mut-defenses.json"],
  "unswept": {"server/pkg/src/big.py::Loader.run": "over the cap of 15 functions"},
  "survivors": [
    {"id": "m314424b6276", "label": "real", "reason": "a log whose settings row is past index 1", "defense": "C1",
     "test": {"file": "test_restate_latest_settings.py", "receipt": "replay-m314424b6276.json"}},
    {"id": "m7d2bb8318cb", "label": "real", "reason": "...", "defense": "C2", "no_test": "needs a refused-delta fixture; adapter owner"},
    {"id": "m9a0b1c2d3e4", "label": "real", "reason": "...", "not_defense": "a telemetry branch the change does not touch or claim"},
    {"id": "m2f1e0c9a8b7", "label": "noise", "reason": "only the write-back span's outcome label changes"}
  ],
  "properties": [
    {"claim": "\"a Rel app edit carries the saved settings forward unchanged\" (PR body)", "law": "two views agree",
     "file": "test_prop_restate_settings.py", "oracle": "stored_model_settings", "kills": ["m314424b6276"],
     "receipt": ["replay-prop.json"]}
  ]
}
```

| Field | Rule `finish` applies |
| --- | --- |
| `changes` | The saved `srcly changes --json` output. Every changed code function in it needs a receipt that covers its first line, or an `unswept` entry |
| `unswept` | `{"<path>::<name>": "<why>"}` for each changed function left unswept: over the cap, no runner reaches it |
| `receipts` | srcly `--receipt` files (schema 1, as srcly wrote them: `srcly`, `command`, `started`, `checkout` and `counts` that match the rows) of the sweep and the defense mutants, N/A ones included, all on one commit (`target.head` when set). A whole-diff receipt (`functions[]`, srcly `--changed`) counts for each function in it, and its `changed.skipped` reasons stand in for `unswept`. Proof receipts never go here. Or `"skipped": "<why>"` instead, only when `changes` lists no changed code function |
| `survivors[]` | One per mutant id that survived in any receipt, no more, no fewer: `id`, `label` (`real`, `equivalent`, `noise`) and `reason`. A `coverage: none` survivor (no test ran its lines; for a drop-guard, its body) not labeled real also needs `dead_line` |
| `defense`, `not_defense` | A real survivor needs one: the candidate whose defense holds the line, or why the change claims nothing there. A surviving agent-written mutant always has `defense`. A real survivor with `defense` needs `test` or `no_test` |
| `test` | `file` (the new test, in the run folder) and `receipt` (one name or a list): a srcly run on the sweep's commit, not N/A, control killed, that lists the test and shows this id killed with a failure in that file (any failure, when the new test is the only one listed: `node --test` names no file). Only a `real` survivor gets one |
| `no_test` | Why no test was written in the gate, and who writes it |
| `properties[]` | `claim` quoted with where it is made; `file`, which calls `@given(` or `fc.property(` and fixes the seed in code (`derandomize=True`, `@seed(N)` or fast-check `seed: N`); `oracle`, the reader it asserts through, as the file calls it; `kills`, every id it kills, at least one of them a survivor of the sweep; and `receipt` showing each killed by a failure in that file |
| `target` | Top level, optional: `{"gate": "TASK-NNNN/gate-<pr>", "pr": <n>, "repo": "<name>", "head": "<sha>"}`. Names the gate in the corpus when the run folder's path doesn't, and pins the commit every receipt must be on |

The corpus row per mutant keeps the gate, the receipt's path, the mutant (id, function, line, operator, old and new text), its outcome, runner and coverage, and the triage: label, reason, defense, test and the properties that kill it.

## Frequency ladder (per hole)

Judge each hole *given the holes before it*. The question is "when the earlier holes are open, how often is this one open too, for the person who'd hit it?"

| Band | Score | Means | Example |
| --- | ---: | --- | --- |
| `always` | 0 | True in every run of the feature; not a defense | each import reads the file |
| `routine` | 1 | Most users hit it in a normal week | a file with a header row |
| `occasional` | 2 | Some users, or every deploy, restart or second tab | an import retried after a restart |
| `rare` | 3 | An unusual but legitimate setup or timing; `why` starts with **odd action** (scores 2) or **unlikely timing** (scores 3) | two imports finishing in one clock tick |
| `contrived` | 5 | Hand-edited state, an attacker the threat model excludes, or several rare things at once | a checkpoint edited by hand |

## Harm ladder

| Harm | Means | Test within distance |
| --- | --- | ---: |
| `cosmetic` | Wrong text, log noise; nobody acts on it wrongly | 1 |
| `recoverable` | Visible failure; a retry or reload fixes it | 2 |
| `stuck` | Visible failure the user can't get past without help | 3 |
| `wrong` | Silently wrong result, grade, number or saved state | 5 |
| `exposure` | Sensitive data or a privileged surface reachable by someone who shouldn't reach it (judge by what is exposed: dev-tool fixtures are not user data) | 6 |
| `loss` | User data destroyed, or a write silently dropped | 6 |

## The rule

- **Distance to harm** is the sum of the hole scores. A `rare` hole whose `why` starts "odd action" scores 2, not 3: a real user does it now and then and can't recover by understanding what happened. Lower means closer to happening.
- **Slices** is the number of holes that aren't `always`: the real defenses.
- A candidate with any `contrived` hole is **skip**, unless its harm is `exposure` or `loss`, then **note**.
- Otherwise it is **test** when its distance is within the harm's line, **note** within three more, and **skip** beyond that.

The thresholds are deliberately coarse. They exist so two agents put the same candidate in the same bucket once they agree on the bands; the judgment lives in the bands and their reasons. If the rule gives an answer you think is wrong, override it with `bucket` and say why, and consider whether a band is off first.
