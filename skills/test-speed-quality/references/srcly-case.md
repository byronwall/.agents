# The srcly case, December 2026

How srcly's pull-request CI got slow, and what made it fast. All numbers come from GitHub Actions runs of `release.yml`.

## How it grew

| Period (2026) | Median wait | Server tests | Server test step | Browser tests |
| --- | --- | --- | --- | --- |
| Oct 5-15 | 69 s | 203 | 31 s | none |
| Oct 26-Nov 5 | 285 s | 542 | 93 s | 17 in 68 s |
| Nov 26-Dec 5 | 398 s | 816 | 196 s | 56 in 188 s |
| Dec 6-12 | 605 s | 926 | 395 s | 58 in 164 s |
| Dec 18-20 | 936 s | 1,187 | 708 s | 75 in 597 s |

The step times come from the run with the median wait in each period, so they include runner noise.

- **Each test got more expensive.** The server suite went from about 0.15 s to about 0.6 s per test. The rise from 0.25-0.3 s started on Dec 9, a day after `test_mutate.py` arrived, and it continued as that file grew: about 100 tests, many of which start a real test run in a small repo.
- **The alarm was heard and then silenced.** The browser job's comment said "Stays under 3 minutes". On Dec 19 the job reached its 10-minute limit after every test had passed. PR #981 raised the limit to 20 minutes and changed the comment to "About 9 minutes". It named sharding as the lasting fix and left it open.
- **The suites ran in a line.** `build` ran the engine tests, then the server tests, one test at a time.

## What helped

| Change | Median wait after it | Lesson |
| --- | --- | --- |
| Start | 937 s | |
| Three slow tests cut (#1120) | 890 s | Saved about 100 s in local runs, but CI noise hid it |
| 4 pytest workers (#1121) | 487 s | The largest gain. Exposed two tests with tight time limits |
| `build` in 3 parallel jobs (#1123) | 488 s | No gain alone: the browser job became the longest |
| Browser tests on 2 machines (#1124) | 425 s | Playwright's own `--shard` would have given 250 s against 155 s, so the split uses measured file times |
| Cancel stale runs (#1126) | 406 s | Frees runners when a stack is pushed |
| Server tests on 2 machines (#1135) | 298 s | One group takes "everything else" |
| Engine tests on 2 machines (#1136) | 321 s | One run. The engine job fell from 198 s to 91 s, but it was not the longest |
| Browser tests on 4 machines (#1137) | 234 s | One file took 170-200 s, so it had to be split by test title |

A docs-only PR now takes 15 s (#1125).

## The test costs that broke a rule

| Test | Cost | Cause | Fix |
| --- | --- | --- | --- |
| `test_dataflow_trace.py`, two `impact` tests | 42 s + 39 s, now 11 s + 10 s | The default root indexed the whole repo to look up one name | Pass the example folder as the root |
| `test_ranking_parity.py` | 18 s, now 3.7 s | Ran lint and engine facts that no assertion read | Turn both off |
| `python-facts.test.ts` | 34 s, now 8 s | Ran mypy on the whole server, as a server test already did | Remove it, and move its checks to the server test |
| `test_endless_loop_times_out...` | Failed under load | 1 s limit | 4 s limit |
| `test_srcly_server_handler_body...` | Failed 4 of 4 times at 6 and 8 workers | A 30 s query limit ran out, and the empty answer looked like "no routes" | 300 s limit, and an assert that shows the answer |
| `dataflow.spec.ts` | Keeps the suite at one worker | It edits a shared example file, and CI uses fixed ports | One machine for each group |

## What did not help

One scan worker, `--dist worksteal`, no pytest plugin autoload, Chromium's headless shell, and 6 or 8 pytest workers on a 4-core runner. Each gain was inside the noise.

## What is still true

The machine time per run was 1,136-1,568 s before and 1,305-1,367 s after. The wait is short because the work runs side by side. Three server files (`test_mutate.py`, `test_dataflow_trace.py`, `test_dataflow_smoke.py`) still take about 460 worker seconds.
