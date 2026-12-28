# Worker brief

Fill in the `<...>` parts and add the group's triage section, then paste this.

You own issues <numbers> in <repo>. Fix them, prove each fix, open the PR, and
end. The orchestrator watches CI and merges.

**Start.** Read the repo's AGENTS.md and the triage section. The triage is a
lead: confirm each cause in the code. Make your own worktree:
`git -C <checkout> fetch origin && git -C <checkout> worktree add <path> -b sweep/<group> origin/main`.
Never edit the main checkout. Other workers are in <files>: do not touch those.

**Fix**
- Reproduce the fault first, at the real entry point. Fix the cause in every
  place that shares the rule, not only the place that the issue names.
- Use the simplest fix. Extend an existing test before you add one.
- One commit per issue, with `Closes #N` in the body. Commit each verified step.
  Author and committer: `Byron Wall <byron@byroni.us>`.
- No employer or customer material in code, tests or text.

**Review.** For core logic (saving or merging data, concurrency, caching,
analysis), run `codex_review.py --repo "$PWD" --hazards` from the `codex-review`
skill before you write. After the fix do a `break-it` pass with that skill, at
most 3 rounds. Run round 2 or 3 only if the round before found a real break.
- Fix only breaks that are new in this change, reproduced and worse than
  cosmetic.
- An older fault that the review finds goes in your report. **Do not fix it.**
- If round 3 still breaks with harm `wrong`, `exposure` or `loss`, push the
  branch, open no PR, and report it as parked.

**Checks.** Do not wait more than you must. Put **one** wait in each message, of
4 minutes or less. Two waits in one message run back to back, your cache
expires, and your whole conversation loads again.
- While you work, run only the tests for the files you changed.
- Before the push, run typecheck, lint and those tests once. CI runs the full
  suite. Run a heavy suite here only if CI does not have it.
- Run each heavy command through `~/.claude/scripts/heavyq run --`, chained in
  one call.
- Stop every process you started, by its ID.

**PR.** Load `pr-description`. Follow the repo's title and changeset rules. Add
before and after screenshots for a visible change. Push and run `gh pr create`.
Do not merge, publish or deploy. **Do not wait for CI.** Delete `node_modules`
in your worktree and end.

**At about 150k tokens of context, or when told to stop:** commit, write what is
done and the next step to `<task folder>/handoff/<group>.md`, and end.

**Report**, under 200 words: the PR; each issue as fixed, already fixed or left,
with its proof command; behavior changes; older faults found (one line each, with
P0/P1/P2 and whether you reproduced it); checks that did not run.
