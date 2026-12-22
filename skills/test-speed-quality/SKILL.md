---
name: test-speed-quality
description: "Keep tests fast and honest, and keep pull-request CI short. Use before adding or changing tests that start a process, browser, server, type checker or repo; when editing a CI workflow; when raising a test or job timeout or adding retries; for slow CI, flaky tests, \"why is CI slow\", \"speed up the tests\"; or to audit a repo's test suite and CI time."
---

# Test speed and quality

CI gets slow one reasonable test at a time. srcly went from a 69 s wait to 936 s in ten weeks, and no single PR caused it. Server tests grew 6 times, but their total time grew 23 times, because the newer tests each cost more. The evidence for the rules is in [references/srcly-case.md](references/srcly-case.md).

Pick the part you need:

- **You add or change a test:** "Write the test".
- **You edit CI, a timeout or a retry:** "Change CI".
- **Someone asks why CI is slow, or wants an audit:** "Audit a repo".

The limits below are defaults. A repo's own documented limit wins.

| What | Limit | When it is over |
| --- | --- | --- |
| One new test | 2 s | Find a cheaper way, or say in a comment why it must cost that much |
| Tests one PR adds | 15 s of test time in total | Say the number in the PR body |
| PR wait, median | 5 min | Plan a fix |
| PR wait, median | 8 min | Fix it before the next feature adds tests |
| Tests that pass only on a retry | 0 | Fix the cause. A retry is a failure that nobody sees |

## Write the test

1. **Name the failure it catches.** Write the input, the wrong result, and who sees it. If an existing test fails for the same reason, extend that test or stop.
2. **Use the cheapest level that can fail that way.** Start a browser, server, engine, type checker, package install or git repo only when that boundary is what you test. Keep one real test for each boundary, and put the many cases in plain function tests below it.
3. **Give it the smallest input.** Point it at a small fixture, never at the whole repository. Check what default root, glob or index the code uses.
4. **Turn off work that no assertion reads.** If the test checks a ranking, it does not need lint results.
5. **Share expensive setup, not state.** Build a costly read-only thing once for each file or session. Give each test its own temporary folder, port and data, so that tests can run side by side.
6. **Wait for a condition, never for a time.** The wait for one condition gets wide slack, because CI under load is several times slower than your machine. This is not the job's time limit, which stays tight. Do not assert on elapsed time.
7. **See it fail.** Run it without the fix, or break the code on purpose. A test that passes both ways is only cost.
8. **Time it.** Run `pytest --durations=10`, `vitest run --reporter=verbose` or Playwright's list reporter on the file, and compare with the limits.

A test that ends with "takes 40 s" has usually broken rule 2, 3 or 4.

## Change CI

- **Do not raise a timeout to get to green.** A job that reaches its limit is the alarm. If you must raise it to unblock work, start the speed fix in the same turn: a follow-up line in a PR body gets lost.
- **Set each job's `timeout-minutes` to about twice its normal time,** and write the normal time and date in the comment. Then growth trips it early.
- **Do not add a retry to hide a flake.** If retries exist, read what they hide (the script below lists it).
- **Do not let a test skip itself in CI without a trace.** A test that skips when a variable is unset never runs if CI never sets it. Set the variable in CI, or delete the test.
- **Do not run slow suites one after another in one job.** The wait is then their sum. Run them side by side, behind one summary job that keeps the required check's name.
- **The summary job must fail when a needed job failed, was cancelled or was skipped by surprise.** Use `if: ${{ !cancelled() }}` and check each result.
- **Skip code jobs on docs-only PRs with a job that reads the changed files,** not with a workflow `paths` filter. With the filter, a required check never reports and the PR cannot merge. Check which docs the tests read first.
- **Cancel a PR's older run on a new push.** Never cancel tag, release or deploy runs.
- **Print the slowest tests in CI** (`--durations=30`), so the next person can see growth in the log.

## Audit a repo

1. **Measure.** Run the script (read-only, needs `gh`, about 20 s):

   ```bash
   python3 ~/.agents/skills/test-speed-quality/scripts/ci_time.py -R owner/repo [--workflow NAME]
   ```

   It prints the weekly trend, repeated runs, time per job and step, test counts and seconds per test then and now, the slowest files, the tests that no job ran, and the tests that pass only on a retry. Test seconds are wall time, so parallel workers make each test look cheaper than it is.
2. **Find the longest job.** Only that job decides the wait. A faster step in another job saves machine time but no waiting.
3. **Read the code behind the top costs.** Open the slow tests, the test runner config (workers, retries) and the workflow. Name the rule each one breaks. A step that holds many commands hides its cost: read the log's timestamps.
4. **Check the quality of what is slow.** Does a cheaper test catch the same failure? What does each retry hide? A first try that always fails is often a cold server, but read the error: it can be a real bug. Why is each skipped test skipped? Is the assertion something a user or caller sees?
5. **Report a table,** ordered by seconds saved on the longest job:

   | Finding | Evidence (run, file:line) | Seconds on the longest job | Fix | Coverage risk |
   | --- | --- | --- | --- | --- |

   List findings that save no time (skipped tests, hidden failures, missing time limits) in a second table: finding, evidence, what can break unseen, fix.

   Mark each saving as measured or estimated, and each cause as proved or likely. Say what looks good too. An audit changes nothing in the repo unless the user asked for fixes.

## Make it faster

Work in this order. The first two make the suite cheaper. The rest only spread the cost.

1. Remove tests that repeat another test (use the `retire-legacy-tests` skill for a deletion).
2. Shrink inputs and turn off unread work.
3. Run tests in parallel on one machine. Expect to find tests with tight time limits or shared files, and fix them there.
4. Split jobs, then split the longest job over machines. Group by measured time, not by test count. Give one group "everything else", so that a new file always runs.
5. Stop when setup is about a third of a job, or when the gain is smaller than the noise.

Rules for the work:

- Change one thing, measure it in real CI, and keep it only if it helps. Runs of the same code differed by up to 55 s in srcly, so use at least 3 runs before you believe a small gain.
- After each split, add up the tests in all groups. The total must equal the full suite's total, passed and skipped.
- Run the parallel suite at least 3 times. One failure is a failure.
- Report the wait and the total machine time. In srcly the wait fell 75% and the machine time hardly moved, so the tests are as expensive as before, and the growth can come back.
