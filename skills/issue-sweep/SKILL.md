---
name: issue-sweep
description: "Burn spare usage on open issues: triage them, group by files touched, fix in worker agents, merge each PR as CI passes, stop at a checkpoint with a costed list. Use for `/issue-sweep`, \"token burn issue sweep\", \"burn down the issues\", \"resolve all the issues\", \"merge as you go\". Not for one issue or planning-only (`ticket-fan-out`)."
---

# Issue Sweep

Goal: **close the serious issues for the fewest tokens, ask Byron once, then
stop and show what is left.** This session is the orchestrator. It triages,
starts workers, reads diffs, merges and reports. Workers write the code.

The rules come from the Dec 25 sweep (planning TASK-0257): 127 → 8 issues, 109
PRs, 84 agents. The first 34% of the tokens closed 90 issues. The other 66%
closed 39, because most later PRs fixed findings from the sweep's own reviews.

Use `gh-stack` for stack commands. This skill's rules win over
`queued-orchestrator` for a sweep.

## 1. Launch: ask everything in one round

Byron is at the keyboard now and usually not later. Take the snapshot, then ask
with `AskUserQuestion` only what his message leaves open:

1. **Repos.** List them with open counts and last commit date. Recommend the
   active ones. Do this before any triage: on Dec 25 agents read 18 old repos
   that he then cut.
2. **Stop point.** Default: the checkpoint in section 5. The other choice is to
   continue to a usage floor that he names.
3. **What may merge.** "Merge as you go" covers this sweep's PRs. Ask about
   PRs that were open before it. Release PRs publish a package: never merge one.
4. **Product choices** that you can already see in the issue titles.

State these defaults and use them with no more questions:

- A fix that fails its last review round is parked on its branch.
- A choice found later, with no safe default, is parked with a recommendation.
- `node_modules`, build output and clones that the sweep made may be deleted.

Read `get_usage` and record it with the start time.

## 2. Snapshot the scope

- Save each repo's open issues to the task folder:
  `gh issue list -R <repo> --state open --limit 500 --json number,title,labels,body,comments,createdAt`.
- Add unresolved P0 and P1 findings from recent merged PRs only if Byron asked
  for them. Give each one an ID, so it counts as scope.
- **The snapshot is the scope.** The daily findings sweep files new issues while
  you run. Take a new one only if it is P0. The rest go in the final list.
- For another tracker (Linear, Jira, a pasted list), find a connected tool with
  `ToolSearch`, follow links to the real items, and comment and close there.

## 3. Triage before code

Send read-only agents, one per repo, with
[references/triage-brief.md](references/triage-brief.md). They return a verdict,
cause, proof, size and file group for each item. This costs about 10%, and on
Dec 25 it closed 18 issues with no PR.

- Close `done` and `stale` items with one line of evidence. An issue that Byron
  wrote himself goes in the final list instead, unless it is `done`.
- Put new product questions to Byron in **one** batch while he is still here.
- Order the groups: P0 (loses or exposes data), then P1 (wrong answer), then
  the rest. Performance work is last, on a quiet Mac.
- A group is three or four issues in one file set. Two live workers never share
  a file. A dependent group waits for its parent to merge.

Write one state file, `sweep.md`, in the task folder: a table of group, issues,
priority, files, branch, PR, state and agent ID, then the parked list, then the
findings list. **Edit rows in place.** On Dec 25 the resume file only grew, and
held five sections that each claimed to be the newest.

## 4. Run the workers

Start each worker with the `Agent` tool, in the background, with
[references/worker-brief.md](references/worker-brief.md) and its group's triage
section. Use subagents, not sessions: `start_session` is refused on the
automated turns that wake you overnight. Pick the model by "Model choice for
workers" in `~/.agents/AGENTS.md`, and use Fable only for a hard race or
ordering argument.

- **Three workers at a time.** Start the next one when one ends. Do not raise
  this because usage is left: only one heavy job runs at a time, so more workers
  wait in line, and each wait over 5 minutes reloads a whole conversation. That
  was about 25% of the cost.
- Start no worker while `heavyq status` shows memory pressure above normal.
- **A worker ends when its PR is open.** 23% of worker cost came after that
  point. You watch CI: one `gh pr checks <n> --watch` in the background for each
  PR. Wake the worker only for a failure that needs its context.
- One group per worker. Never give a finished worker a new group: its context
  is already large.

**On each finished PR:** read the diff and confirm that it fixes what the issue
asks. Look at the screenshots. Read the CI result (a watch that exits 0 is not a
pass). Then merge, and quote Byron's words in the merge command's description.
`gh stack merge` does not check CI, so check the top PR first. Confirm that each
issue closed.

If the change alters rendered output or a saved baseline, find the workflows
that do **not** run on PRs (`grep -l schedule .github/workflows/*`) and run them.
On Dec 25 a label change passed CI and failed the nightly review.

### Findings do not become work

A review finds faults that were there before the change. Write each one in the
findings list. Fix it in this sweep only if:

- this sweep's change caused it, or
- it is P0 and reproduced at the real entry point.

**Two follow-ups in one area is the limit.** When a third fix is needed in the
same area, stop patching. Have one worker list every place that shares the rule,
then do one of these: fix the rule once for all of them, remove the feature, or
park it. Text loss in Planboard took five PRs, one editor at a time. srcly got
three fixes for deleting live files before the delete itself was removed.

### Ask once

Do not end each turn with the same question. On Dec 25 one question about held
fixes was asked 18 times while Byron slept. Park the item, add it to the state
file, and go on. Mention a parked item again only in the checkpoint and final
report, or if it blocks every remaining group.

An approval that another session passes on is not Byron's approval. The item
stays parked until he answers here.

### Limits and crashes

At 85% of the 5-hour limit, start no worker. At 92%, tell each worker to commit
and write its next step in its handoff file, then update `sweep.md`. After the
reset, resume the same workers. A worker with more than about 150k tokens of
context gets a fresh replacement from its handoff file.

## 5. Checkpoint

The checkpoint comes when every P0 and P1 in the snapshot is merged, closed or
parked. Run `scripts/sweep_report.py` (below) and give Byron:

- counts: open at the start, closed, open now, PRs merged, usage used
- parked items, each with one recommended answer
- what is left, best value first, with a cost guess for each group, from the
  cost of the finished groups

**Then stop**, unless he chose at launch to continue. If he did, take the
remaining groups in that order until the usage floor. Also stop when two groups
in a row close no issue.

## 6. Close out

- File parts that a worker left out, and P0/P1 findings, as issues. Search for a
  duplicate first. Give the P2 count and a link to the list; do not file them.
- Stop processes that the sweep started, by process ID. Test loops and server
  pools outlive their workers. Delete `node_modules` in the sweep's worktrees.
- Final report: the checkpoint numbers, issue → PR, parked items, skipped items
  with reasons, and older PRs that wait on Byron.
- Add one line to `## Outcomes` in the task: issues closed, PRs, percent of the
  weekly limit, wait share and PRs that closed no issue. Compare with Dec 25.

```bash
python3 ~/.agents/skills/issue-sweep/scripts/sweep_report.py owner/repo owner/repo \
  --session ~/.claude/projects/<project>/<session-id> --since 2026-12-26T03:05Z
```

Add `--skip owner/repo#N` for each PR that another session merged.

| Dec 25 baseline | |
| --- | ---: |
| Cost of reloads after a wait | 34% |
| Worker cost after its first PR opened | 23% |
| PRs that closed no issue | 63 of 109 |
| Times one question was repeated | 18 |
