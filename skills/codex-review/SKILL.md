---
name: codex-review
description: "Codex as the second finder in a break-it review: one read of the change for candidates, then verify rounds that read only the fix commits (max 3 rounds). Use for \"have Codex review this\", \"the gnarly parts\", and before any PR changing core logic (algorithms, merging data, concurrency, caching)."
---

# Codex review: the second finder in a break-it pass

A review of core logic is a `break-it` pass. Codex (`gpt-6.3-astra`, high effort, told not to edit tracked files) joins it as a second finder: it reads the change once and returns candidate breaks in the break-it ledger shape. It does not pass or fail the change. Only a break that you reproduce at the real entry point blocks the merge (break-it's fix list). [DESIGN.md](DESIGN.md) says why: the old verdict loop found about 6 new findings in every round and never converged.

Sandbox: Codex runs workspace-write, so the repository, `$TMPDIR` and tool caches (uv, Ruff, npm, pnpm, bun, pip) are writable and its probes and tests can run; the script reports any tracked file Codex changed. Network is off by default. Pass `--network` up front when the review needs it (a dependency download, a running app on localhost, a public URL), rather than waiting for a failure; `gh` still can't authenticate inside the sandbox, so hand PR comments in through `--focus`.

The script owns the model (`MODEL`, passed as `-m`) and break-it's triage rule (it imports `cheese.py`). To change the model, edit `MODEL`.

## The review, in order

1. **Start the break-it pass.** Pin the target and write the boundary card (break-it steps 0 and 1). The run folder holds `ledger.json`.
2. **Commit and pin the SHA**, never `HEAD`. Write a focus file in the repo's `tmp/` (`tmp/codex-focus-<slug>.md`; the slug becomes the Codex thread title) with:
   - the goal in product terms, and the invariant that must hold;
   - what the change does, in a few lines;
   - the boundary card's actors, entry points and outputs, so Codex aims at the same boundary;
   - who uses this and on what inputs (for an analyzer: which real repos it runs on).
   Do not argue that the code is right. Codex anchors on your conclusion.
3. **Round 1, find (background, 5 to 15 minutes).** Write your own candidates into the ledger while it runs:

   ```bash
   python3 ~/.agents/skills/codex-review/scripts/codex_review.py --repo "$PWD" --rev <base>..<sha> \
     --focus tmp/codex-focus-<slug>.md --ledger <run>/ledger.json --out tmp/codex-review-<slug>.log > tmp/codex-triage-<slug>-r1.md
   ```

   Codex's candidates land in the ledger as untested `X1`, `X2` … rows, bucketed by the same Swiss-cheese rule as yours. Read each `X` row's bands. Fix a band that is wrong, and say why in `bucket_reason` (for example, an input shape that `rg` finds zero times in real code is `contrived`). Merge an `X` row that duplicates one of yours into yours.
4. **Finish the break-it pass** (steps 2 to 6) over the whole ledger. Test-bucket candidates get probed at the real entry point, whoever found them. The fix list from `cheese.py finish` is the complete set of must-fix items. Freeze the ledger now: later rounds add candidates only from the fix commits.
5. **Fix only the fix list.** Commit. Rerun each fixed break's probe and its control (break-it step 4).
6. **Round 2, verify**, only if you changed code in step 5. Codex reads only the fix commits:

   ```bash
   python3 ~/.agents/skills/codex-review/scripts/codex_review.py --repo "$PWD" --rev <fix-sha> --since <sha> --round 2 \
     --focus tmp/codex-focus-<slug>.md --ledger <run>/ledger.json --out tmp/codex-review-<slug>-r2.log > tmp/codex-triage-<slug>-r2.md
   ```

   The script drops any candidate whose file is not in the fix diff. Exit 0: nothing new in the test bucket, so you are done. Exit 3: probe each new test-bucket `X` row at the entry point. A row that holds is done. A row that breaks goes on the fix list. Fix it, then run round 3 with `--since <fix-sha>`.
7. **Round 3 is the last.** Exit 4 (STOP) means a test-bucket candidate with harm `wrong`, `exposure` or `loss` is still in the fix commits. Probe it. If it breaks, do not fix it again and do not open the PR: push the branch and send Byron the ledger, the round output and the architecture note. Wait for his call.

Exit 2 at any round means Codex could not run (the reason is on stderr).

## What blocks the merge

Only a row on break-it's fix list blocks: `broke`, reached at `entry`, `base` `differs` or `n/a`, and harm worse than `cosmetic`. Everything else goes in the PR body under `## Open findings`, in the shape `pr-description` gives:

- note-bucket and untested candidates, with their holes: accepted risk, named on purpose;
- `broke-below` rows, with what reaching the entry point would take;
- pre-existing breaks (`base: same`), each with a suggested issue.

Do not fix a candidate that you did not reproduce. Do not start another round to look for more findings. When a round finds nothing new in the fix commits, the review is done, even if a fresh read could find more.

## Feed findings back into guidance

The goal is fewer breaks next time. The script appends every candidate to `~/.agents/review-findings.jsonl`, keyed by the origin repo (`owner/name`), with its `class` (such as `divergent-paths`), its `bucket` and a `prevent`: `check`, `test`, `standard`, `architecture` or `none`.

- **Before you write core-logic code**, run `codex_review.py --repo "$PWD" --hazards`. It prints this repo's most common test-bucket finding classes and what prevents them. Put the result in a worker's brief and in the focus file. The script also gives it to Codex.
- **When the review ends**, run `codex_review.py --repo "$PWD" --close <slug>` and act on each group:
  - `check` and `test`: add them in this PR. A check that would have caught the break beats any prose rule. The script also lists here a `standard` whose written rule already existed and did not stop the finding.
  - `standard`: add one line to the repo's `CODING_STANDARDS.md`, and create the file if it is missing. The script lists a standard only when its class has come up in two or more reviews in this repo.
  - `architecture`: propose a follow-up session with the design change.
  - "No action yet": nothing to do. Candidates outside the test bucket stay here.
- Say in the PR body what the close step added.

## When Codex cannot run

- `model_not_found` or "Model metadata … not found": the CLI is too old for the pinned model. Run `brew upgrade --cask codex`. Do not change `MODEL` to get around it.
- Never call `codex exec` without stdin closed (`< /dev/null`, or the script). It prints "Reading additional input from stdin..." and waits forever.
- If Codex refuses the review, for example when OpenAI's safety filter stops a security-related change, finish the break-it pass without it. Do not reword the focus or the prompt to get past a filter.
- If Codex cannot run at all, finish the break-it pass without it and say so in the PR body.
