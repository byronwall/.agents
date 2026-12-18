---
name: break-it
description: "Try to break a change on purpose, judge which breakages matter, reproduce the worthwhile ones and write up what held and broke. Use for \"break it\", \"try to break this\", \"break-it pass\", the fault-testing step of a review gate, adversarial testing of a PR or feature, \"what could go wrong\", even unnamed."
---

# Break it

Break the change on purpose, but spend the effort where a real person would get hurt. The run has six parts: **inspect** the boundary, **triage** candidates with a Swiss-cheese read, **test** the ones worth it, **verify** each result, **explain** with diagrams, and **summarize**. The triage is what makes this different from poking at edge cases: every candidate names the conditions that must line up, how often each is true, and who would be there when they do, so "legitimate problem" and "deep in the internals, accept it" are decisions you can show, not moods.

Keep the ledger, probes, raw evidence, diagrams, and report in a **run folder**. Use the owning task's artifact directory when the project provides one. Otherwise, use session scratch space or a Git-ignored directory. Budget about 45 minutes for a typical PR.

Keep checkouts, dependencies, and generated corpora in a separate **work folder** in scratch space. Record each tree and how to recreate it in the ledger's `reproduce` field or `working-files.md`. Retain small evidence files the ledger cites in the run folder. Run the bundled helper commands from this skill folder, or use the absolute path to the script in your installation.

## 0. Pin the target

Write down, at the top of the report: the change (PR, branch or commit range), its head SHA, the base it is compared with, and how you can run it (a dev server, a test harness, a CLI, a unit-level probe), including the working directory and config files it reads. Fetch the base first; a stale base makes pre-existing failures look new. For a stacked PR, the base is the commit this layer sits on: the parent of the PR's first commit (`gh pr view <n> --json commits --jq '.commits[0].oid'`, then `<oid>^`). Not `git merge-base origin/main`, which sweeps in every layer below, and not the parent branch's current tip, which may have moved since a restack. Say which commit you used.

Test the pinned head. Commits pushed after it are not part of the target; look at them only in step 4, to say whether a break you already found is fixed there. If nothing can run the code at all, say so now: the run then ends at a triaged ledger and the report marks every candidate untested.

Set up a way to run the **base** too, without touching the checkout, because step 4 needs it for every break: `git archive <base-ref> | tar -x -C <work>/base-src`, then run the same probe with that copy first on the path (for Python, `PYTHONPATH=<work>/base-src/<pkg-root>:<run>`; note that `python <run>/probe.py` puts the run folder, not the current directory, on the path, so set `PYTHONPATH` explicitly for both head and base).

## 1. Inspect: find the boundary

Start at the changed code and walk outward until you hit something real on each side, then stop. Walking out matters because the best findings usually live just outside the diff, in the caller that assumes an order or the deploy config that picks the code path. Stopping matters because past the first real boundary you are auditing the whole system.

- **Inward (inputs):** follow callers out to a real entry point, something a person, another process, a deploy or a clock drives: a route, a socket message, a CLI flag, a scheduled job, a config value, an environment variable, a file the app reads. Then take one more hop to whatever selects this code path (feature flag, config, deploy template).
- **Outward (outputs):** follow what the change produces until it lands somewhere you can observe: UI text, a response body or status, a stored row or file, a log line, a trace span or metric, a message to another service.

Write the **boundary card** in the run folder (`boundary.md`), using [references/inspection.md](references/inspection.md) for the checklists:

1. **Actors and entry points:** who or what drives each input, including the ones the author didn't picture (a second tab, a second user, a retry, a scheduled job, an agent, an old client during a deploy).
2. **Inputs and how each can vary:** for each input, the variations from the input catalog that make sense here. Say which you'll consider and why the rest don't apply.
3. **Outputs and where each is observed:** the destination and the exact thing you'd look at (the UI string, the query, the log event name, the span).
4. **Implicit assumptions:** what the internals rely on without checking: ordering, single writer, idempotence, timing, a value being present, a process staying up, a cache being fresh, one process per host. Each assumption names the code that relies on it (`path:line`).
5. **Claims:** each behavior the PR description, docs or comments promise ("the tint and tooltip always agree", "refused requests are logged"). Security concerns receive source review and remediation guidance. Use runtime probes and mutation tests for functional correctness and reliability. Each functional claim is a candidate, and a claim a probe contradicts is reported whatever its harm, because the reviewer will believe it. For each defense the change adds or keeps (a lock, a lease check, a retry, a guard), name the real event that opens the hole it closes and look for that event in the last 30 days (traces, logs, bug reports). If nothing shows it happening, report "defense with no live hole" next to the breaks: a reviewer may prefer deleting the code to proving it.
6. **Fault seams:** each place a fault can be injected (kill the process, drop the connection, delay a call, return an error, reorder two events, run two copies), how you'd inject it here, and which output would show it.

Where to look first: the `srcly changes ... --json` you save for step 4 already labels each changed function's `buckets` (`complex-and-changed`, `new-hotspot`) with complexity before and after. List the labelled functions on the boundary card and probe their inputs and assumptions first. It's an order, not a filter: skip nothing.

Then draw the boundary diagram ([references/diagrams.md](references/diagrams.md)). If you can't draw it in about a dozen boxes, you walked too far.

## 2. Triage: the Swiss-cheese read

Turn the card into candidate breakages. A candidate is a story: *who* does *what*, which *holes* line up, and what *harm* follows.

If one running server or harness can answer many candidates with a command each, run that cheap sweep now and record the results as you write the candidates. The triage still decides which candidates get the deeper work (the real-boundary check, the control, the base run, the diagram) and which are reported as accepted risk even though a probe touched them.

Write each candidate into the ledger (`ledger.json`, format in [references/ledger.md](references/ledger.md)), then run the script from this skill folder to group them.

```bash
python3 scripts/cheese.py triage <run>/ledger.json
```

For each candidate:

- **List the holes:** the conditions that must all be true, one per defense layer (deployment shape, client behavior, timing, a check in the code, a user action). Merge two holes that always come together; that is one slice, and counting it twice makes a candidate look safer than it is.
- **Band each hole** on the ladder: `always`, `routine`, `occasional`, `rare`, `contrived`. Judge each *given the holes before it*. For a tool that reads code or data (an analyzer, parser or importer), band an input shape by how often it occurs in real inputs: count it with `rg` over the repos the tool runs on and put the count in `why`. Zero real occurrences is `contrived`. A one-line reason is required for every `rare` and `contrived`, naming the person and the setup; "rare" without a person is how niche cases sneak in and real ones sneak out. A `rare` reason starts with **odd action** (a real user does it now and then and won't understand what happened) or **unlikely timing** (a race or a coincidence); the script scores an odd-action hole one band closer to harm.
- **Name the harm** on the ladder: `cosmetic`, `recoverable`, `stuck`, `wrong` (silently wrong result or saved state), `exposure`, `loss`. Silent beats loud: a wrong number nobody notices is worse than a crash. Judge `exposure` by what is exposed and to whom: a privileged API or user data is exposure; a dev-only tool's test fixtures readable from another local page is usually `cosmetic` or `recoverable`.
- **Name who hits it:** a real role and workflow ("an editor who imports a file twice", "a developer who fronts the server with nginx").
- **Say what they see, in their words:** `user_sees` is what that person sees on screen or in their output when it breaks ("the page shows only 'Failed to load'", "the total reads 3 instead of 40"). Write hole conditions as situations they would recognize ("the click lands on the menu's padding") and keep code references (`file.tsx:63`) in `note`. `observe` stays the tester's check.

The script sums the bands into a **distance to harm** and buckets each candidate:

| Bucket | Meaning | What you do |
| --- | --- | --- |
| **test** | Close enough to harm for its class | Reproduce it in step 3 |
| **note** | Past the test line, or only through a contrived condition with exposure or loss | Record it as accepted risk with its holes; test it only if one cheap probe (a few minutes) settles it |
| **skip** | Far past the line, or contrived for a lesser harm | One line in the report so the reader knows it was considered |

You may override a bucket by setting `"bucket"` and `"bucket_reason"` in the ledger, for instance when the change exists to close exactly that hole. Say so in the report. Aim for roughly five to ten candidates in **test**; more means the bands are too generous or the boundary too wide.

Before testing, look at the list once more for what's missing. Most real breaks come from six families, and a run that has none from one of them probably skipped it:

- **Second actor:** tab, user, process, retry, and an edit made while a long operation (build, install, deploy, refresh) runs. Test it with two real clients against the running system, not two calls in one test.
- **Lifecycle:** restart, deploy, reconnect, cancel mid-flow.
- **State shape:** empty, missing, duplicate, stale, very large, written by an old version.
- **Trust:** input from someone the code assumes is friendly.
- **Every variant:** each kind in a union, enum or spec type, run through every consumer of it, and each alternate path (traced or untraced, cached or fresh, fast path or slow path) run through every check. List the kinds and paths from the code itself, not from the tests; the kind the tests never build (an `xfail`, a `None`, a new enum member) and the path a check forgot to opt into are where consumers break.
- **Consistency:** two outputs built from the same fact by different code (a color and its tooltip, a count and its list, a status line and the log) must agree. Find each pair and feed one input that sits on the boundary between their two derivations.

## 3. Test: reproduce the top candidates

**Set up once, up front.** Start the system the way a user meets it (the app, the server and a client, the CLI in a real checkout), on head and on the base, with the data or model the change touches. That one shared setup serves most candidates, so a candidate that needs only it is never `untested` for setup cost. If nothing can be started at all, the report's verdict line begins "Not run against the app:" and every result below it is a lower-level result.

**Use it once, normally, before any edge case.** On head and on the base, do the two or three most common things a user does that the change touches (open the thing, switch between two of them, save a setting, run the main command), in the same order on both, and keep each step's screenshot or output side by side. Any difference the change didn't promise is candidate C0 and goes first in the results. Edge-case hunting finds the odd break; this finds the one every user hits on the first day.

**Exercise every surface; don't just look at it.** Each surface on the boundary card gets the interaction a user would make: click it, submit it, retry it, open what it links to. A screenshot of a hover card proves it renders, not what a click in it does. Each `held` defense also gets at least one sibling shape of the input class it guards (the other key kind, the other branch of the union, the grouped and the keyed form), because a guard that holds for the shape you tried often misses its neighbor.

Then work the **test** bucket in order, broken-likely first. For each:

1. **Write the hypothesis** in the ledger: "with X and Y, Z happens, visible as W."
2. **Pick the cheapest probe that reaches the real boundary.** A unit-level probe of the changed function is fine for exploring many inputs fast, but a candidate that breaks there must also be shown at its real entry point (a click in the running app, a request to a running server, the real CLI, a killed process, a real job run), because the layers above may close the hole. Record `reached` on every tested candidate: `entry` (the real entry point), `stack` (the real code path in-process, such as a test of the public builder or a pipeline call) or `unit` (one function). A failure seen only at `stack` or `unit` is `broke-below`, not `broke`, until the same input breaks at the entry point; its `note` says what reaching the entry point would take, and its `route` names the real caller or actor that would get there ("the Settings page's Apply after a draft edit"). When no caller reaches it, write `route: "none"`: the row is accepted risk, not a break, and stays out of the verdict. Broke-below rows with a named route were real about as often as entry-point breaks; rows whose own report said no production caller does this were all noise. `cheese.py finish` refuses a `broke` that didn't reach the entry point and prints how many tested candidates did.
3. **Run it and keep the evidence** in the run folder: the script, the command, its raw output, a screenshot, the query and its result. Name files by candidate (`c3-duplicate-import.txt`). Evidence that only exists in your context is gone when the session ends.
4. **Prove the probe can fail.** A probe that never fails proves nothing. For every `held`, record a **control**: run the same probe against a version with the defense removed (a mutant, the base, or for wholly new code the inner function called without the defense in front of it) and show it then reports the failure. This is the step most passes skip, and the reason "it held" is often worthless.
5. **Record the result:** `held`, `broke`, `broke-below` or `inconclusive`, using the receipt fields in [the ledger reference](references/ledger.md). A candidate checked only by reading the code is `untested`, with what you read in `note`: reading can decide a bucket, never produce `held`. Record the boundary actually reached in `reached`; a lower-level failure is `broke-below` (item 2), and a source comparison alone is `untested`.

Keep it bounded. If a candidate needs more than about twenty minutes of setup beyond the shared setup above (a second machine, a cloud deploy, a crash of a managed service), write down what it needs and mark it `untested`, even in the test bucket; the report's "Coverage gaps" section lists it with that need, and the reader can decide it's worth the setup. Clean up anything you started (servers, temp databases, edited config) and say in the report that you did.

## 4. Verify: new, pre-existing, or fixed

For each `broke` and `broke-below`:

- **Run the same probe on the base.** Same failure there means `base: same`; a pass there means `base: differs` (this change introduced it). This is the line between "fix it in this PR" and "future work".
- **Split `base: same` by reachability.** If the hole was on base but this change opens the route to it (makes a disabled action reachable again, adds a caller, widens who can trigger it), set `newly_reachable` to how, and treat it as new: it goes on the fix list. A plain pre-existing break worse than cosmetic needs `issue`: a drafted issue in the task folder or a tracker key. Without one it merges and is forgotten; `cheese.py finish` refuses it.
- **Rerun on every fix commit.** When a fix for a candidate lands, during the gate or after the review, set `fixed_in` to the fix commit and add two `F` rows (`"fixes": "C3"`) tested on that commit: the original probe at the entry point, and one neighboring shape the fix could have broken (the co-keyed shape next to the keyed one, the other badge that reads the same state). A broken `F` row is a fix regression and goes first in the report. `cheese.py finish` refuses a `fixed_in` without both.
- **Check whether tests catch the failures with srcly.** Use the project-configured srcly command and run it from the package directory with that package’s test runner. The runner needs the package’s dependencies. srcly copies the code, runs the baseline and a control, and bounds each mutant run.
  1. **Sweep the diff.** Use srcly 1.22.1 or later for this receipt workflow. Save the output of `srcly changes --window custom --base <merge-base> --head HEAD --mode net --no-worktree --json` as `<run>/changes.json`. Sweep changed functions with `srcly mutate --changed --base <merge-base> --tests <test files> --receipt <run>/mut-sweep.json -- <runner>`. Use the relevant test files for the change. This avoids suites that depend on unrelated services. For mixed packages, use `--at <path>@<startLine>` with the appropriate runner for each package. Record changed functions without coverage in `mutation.unswept` with the reason. Receipt entries with a skip reason already count as accounted for.
  2. **Write the defense mutants srcly can't make,** for every `broke` and each `held` defense that is the point of the change: drop a call, pass another argument, return early, flip `all` to `any`. Give them to one run per file, each as `--replace '<file>:<old>::<new>'` or `--patch <one-file diff>`: `srcly mutate --replace '...' --patch m2.diff --base <merge-base> --tests <tests> --receipt <run>/mut-defenses.json -- <runner>`. In zsh, write `${F}:old::new`, not `$F:old`, which zsh reads as a modifier. The sweep and defense receipts, N/A ones included, all go in `mutation.receipts`; the proof runs of steps 5 and 6 never do.
  3. **Read the outcomes.** `survived` is a **test gap**, worth naming even when the behavior held. `killed` names every failing test, and on pytest srcly judges the kill: `strength: strong` means a test that runs the mutated line failed on an assertion or an exception through the mutated function; `weak` means only a later error or a test that never ran the line failed, so the behavior is not really pinned: report every weak kill on a defense in Test gaps beside the survivors. `claimed: true` means a test the change touched asserted the failure, the best evidence that the change's own tests guard its defense. A kill with no `strength` (Vitest, `node --test`) you judge by hand from `failed`: check one asserts the defended behavior, else call it weak. `timeout` counts as caught but is listed apart. `not a kill` means nothing ran (setup, import or collection failed), never a catch. N/A (the baseline failed, or the control survived because the tests never run the function) is a coverage gap.
  4. **Triage every survivor,** in srcly's `rank` order (leads first, then the change's own lines, then your mutants, then guards; `rank_reasons` says why), in the ledger's `mutation.survivors` ([the ledger reference](references/ledger.md#mutation)): `real` with the input that tells it apart, `equivalent` with why no input can, or `noise` with the only output it changes (a log, span or message). The input that tells a real survivor apart must be one the code base actually produces: what the package's own callers build through its public entry points, or what the SDK, database or upstream service returns. A difference only a hand-built input exposes (IR, objects, options or SDK results nothing in the code base constructs) is `noise` when that state is reachable in principle but nothing builds it, and `equivalent` when no reachable input tells it apart; a shipped bug that hit the same kind of input shows it is reachable. A survivor `coverage: none` is real unless you can show no caller reaches its lines: verify reachability against actual callers. `coverage: none` means no test ran the mutant's lines, and for a drop-guard those are the guard's body, so the guard line itself may run (a killed mutant on the same line shows it); the gap is that no test enters the body. A real survivor says where it sits: `defense` is the candidate whose defense holds its line (the guard, lock, check or restate the change adds, or one a claim names), and every agent-written mutant that survives has one, since it was written against that defense; `not_defense` says why the change claims nothing on that line otherwise. A `coverage: none` survivor labeled equivalent or noise also needs `dead_line`, why no caller reaches those lines (for a drop-guard, why nothing enters the guarded body). A survivor srcly tagged low-signal (`tags`, `tag_why`, `lead: false`: it only changes a log, span, message or the like) still gets a label, usually noise, but read it: srcly's tags lower rank and never prove noise. Every real survivor goes in the report's Test gaps; equivalent and noise ones go to accepted risk. Calling a real survivor equivalent, or a defense line `not_defense`, to skip writing a test is the loophole this step exists to close: the reason must be one a reviewer can check against the code, and the corpus keeps it.
  5. **Turn each real survivor on a defense into a proven test.** Write the smallest test that names the input from its triage, in the run folder (it ships with the review as a suggestion). Prove it with srcly: the test must pass on the original (srcly's baseline) and kill the mutant, through a failure in the new test itself. srcly reads `--tests` only inside the checkout and you never write there, so prove it in a scratch clone of the pinned head in the work folder: `git clone -q --shared --no-checkout <checkout> <work>/clone && git -C <work>/clone checkout -q <head>`, link the checkout's ignored dependency folders in (`ln -s <checkout>/<package>/.venv <work>/clone/<package>/.venv`, `node_modules` likewise), copy the test into the clone's test folder, and from the clone's package folder rerun the survivor's mutant with the same `--replace` or `--patch` (same file and edit, so the same ID; for srcly's own mutant, `--at` with the same function) plus `--tests <the new test> --receipt <run>/replay-<id>.json -- <runner>`; after that, `srcly mutate --replay <id>` works from the clone. Only the proved mutant's row counts in that receipt: other mutants an `--at` rerun makes are not new survivors to triage. Record the test and receipt as `test` on the survivor. `cheese.py finish` refuses a `test` without that receipt, a receipt that is N/A or whose control survived, a kill by some other test, or a run on another commit. When you can't write one in the gate (it needs a fixture the change lacks), set `no_test` to why and who writes it (a person or a role).
  6. **Turn law-shaped claims into properties.** From the boundary card's claims, quote each sentence shaped like a law: round trip, idempotence, two views agree, invariance ("carries forward unchanged"), sorted or ordered, never throws, newer wins and omitted inherits. Write one property per law that is worth it, with Hypothesis (Python) or fast-check (TypeScript), on a pure seam called directly. Its oracle is the reader on the other side of the boundary (the parser or consumer real callers use), named in `oracle`. Never a copy of the function body: that kills every mutant and proves only that the code equals itself, so it says nothing about the claim. Generate every input state the claim covers, including the ones where the answer is "nothing" (absent, null, set, unknown key; zero, one, many; old and new writers), and let the oracle decide the expected value. Fix the seed in the file: `@settings(derandomize=True, max_examples=200, deadline=None, database=None)` with `HYPOTHESIS_STORAGE_DIRECTORY` in the work folder, or `fc.assert(prop, { seed: 20483, numRuns: 200 })`. Run it in the clone against the function's survivors and srcly's own mutants of it (`--at <path>@<line> --tests <property>`); it counts only when it kills at least one mutant the sweep left alive, recorded in `mutation.properties` with every id it kills and the receipts; the file must call `@given(` or `fc.property(` with the seed in code, not a comment. A property that kills nothing is one line in the report ("held, proves nothing new") and is not shipped. Skip laws whose mutants are all labeled equivalent. Read the shrunk counterexample: it is often an input nobody pictured, and the best example test to offer beside the property. When the test environment lacks Hypothesis, don't install into the checkout's venv: put a folder holding only `hypothesis` and `sortedcontainers` on `PYTHONPATH` for the srcly call.

  **When the project is measuring what mutation adds to review.** Items 1 and 4 change as follows. The rest of step 4 still applies.
  1. **Start at gate start.** Run the sweep as a bounded background job with `--format json`. Name who will read the receipt. Record the srcly build revision, if known, in `mutation.srcly_commit`.
  2. **Freeze before reading.** Probes, triage and the Codex read run without srcly's output. Before opening the receipt, write `review-frozen.md` in the run folder or gate folder: the head SHA, an ISO time with its offset, and the provisional Must fix, Should fix and test-request list. Put the count of items in `mutation.items_frozen`.
  3. **Confirm.** Rerun the survivors against the package's other test files (use tests with available dependencies) with `--at <path>@<line> --tests <wider list> --receipt <run>/mut-wider-<n>.json`. A survivor that dies there is `{"id": ..., "confirmed": "killed-by-wider", "receipt": "mut-wider-<n>.json"}` and needs no label.
  4. **Digest.** Write `digest.md`: the remaining survivors on the function's `changed_lines`, or in a guard or claim the obligations ledger or boundary card names, grouped by statement, with every survivor ID written out (the scoreboard reads IDs from it).
  5. **Label the digest and an audit sample.** Label everything the digest lists as in item 4. From the rest, label 10 (all when fewer remain) chosen with `random.Random(<pr number>).sample(sorted(ids), 10)` and mark each `audit: true`. The others stay unread; `cheese.py finish` counts them instead of refusing.
  6. **Record what mutation added.** `mutation.acted` lists each review item mutation added or changed: `{"ids": [...], "kind": "review-item" | "proven-test" | "landed-test", "item": "...", "in_digest": true|false, "at": "<ISO time>"}`; `[]` when it added nothing. Write `mutation.reviewer_minutes`, the time from opening the receipt to the frozen ledger.
  7. **No hand mutants,** in break-it or the Shakedown: defense mutants go through `--replace` or `--patch`.

  **Replay survivors after fixes.** When a gate re-runs on a new head after fixes, move the checkout the sweep ran in to the new head (srcly finds replay records by checkout folder, so a fresh clone has none) and run `srcly mutate --replay <id> --format json --receipt <run>/replay-delta-<id>.json` for each survivor the review named. Killed means the fix or its test landed: record it in `mutation.acted` as `landed-test`. Survived means the item is still open. When srcly says it can't find the mutant again (its text now occurs twice, or the function moved), sweep that function with `--at` on the new head instead. Hand-written mutants are only for a defense srcly has no operator for, through `--replace` or `--patch`.

  Keep each receipt in the run folder: its mutant IDs replay anywhere, and its `failed` lists are the evidence. With no changed code function in `changes.json` (docs, config, tests only), set `mutation.skipped` to why; a test-only change may still sweep the functions its new tests guard.

Use `cheese.py check` while exploring. Keep probe scripts, captured output and control artifacts in the run folder through handoff and cleanup.

## 5. Explain: diagrams

**Required, never optional.** A brief that says to skip, shorten or "only if time allows" the diagrams does not override this; draw them anyway, or stop and say you could not (for example `draftably` won't run), and `cheese.py finish` fails until at least one `.draft` exists.

Draw, following the `draftably` skill and [references/diagrams.md](references/diagrams.md):

1. **The boundary**: actors and entry points, the changed code, outputs and where they're observed, with the fault seams marked, and each seam carrying the outcome of what was tried there: a red `C3 · broke` marker or a mint `C1 · held` marker on the box where it showed. One diagram. Put the findings on this diagram so reviewers can see where the outcome was observed. Start from [references/boundary-example.draft](references/boundary-example.draft) and merge actors that reach the same entry.
2. **A Swiss-cheese diagram for each of the (at most three) most serious breaks**, plus at most one `held` candidate, whose defense is the point of the change. Other breaks stay as rows in the results table, and cosmetic breaks get no diagram. Don't draw other kinds (one box per attack, a per-milestone summary): they repeat the results table. Generate the skeleton, then write its subtitle by hand:
   ```bash
   python3 scripts/cheese.py draft <run>/ledger.json C3 > <run>/diagrams/2-c3-duplicate-import.draft
   ```

Every diagram in a run uses one palette and one layout per kind, so a reader can tell at a glance which kind it is and whether anything broke ([references/diagrams.md](references/diagrams.md)). Titles start with the kind and verdict: `Boundary · …`, `Broke · C2 · …`, `Held · C1 · …`. A held diagram ends in a mint box saying what the user sees instead, never a red one. Don't `vary` or hand-set the Swiss-cheese layout the script writes; for the boundary, run `draftably check <file> --metrics --fit slide` and apply `draftably vary`'s recommendation once if it warns. The subtitle says what you found in about ten words, in the user's terms, never what the picture shows.

## 6. Summarize

Before presenting the final report, run `python3 scripts/cheese.py finish <run>/ledger.json` against the retained files. Resolve each error or record the candidate as `inconclusive` or `untested` with the reason in `note`. Include the coverage gaps printed by the command. “Evidence complete” means the receipt fields and files are present. The agent is responsible for interpreting the observations and controls. Its last lines are the mutation denominator for the report's Test gaps.

If the project tracks mutation results, run `python3 scripts/cheese.py corpus <run>/ledger.json --to <corpus.jsonl>` from this skill folder after `finish` passes. Set `BREAK_IT_CORPUS` to reuse the same destination. Set `BREAK_IT_WORKSPACE` to store paths relative to the project’s evidence workspace. Analyze labels with `python3 scripts/tune.py report --corpus <corpus.jsonl>`.

Write `report.md` in the run folder from [references/report-template.md](references/report-template.md): a verdict line, the fix list, the results table (`cheese.py results`), a short card for each serious break, the PR claims that didn't hold, the accepted risks, test gaps, and what wasn't tried and why.

**Count only the breaks that matter.** The verdict line's break count is `cheese.py finish`'s "Breaks that count": broke and broke-below rows worse than cosmetic, new or newly reachable, with a route to the entry point. Cosmetic breaks go in one "Minor" line each, with no card or diagram, and they are not fixed in the gate unless the author wants them.

**End with a fix list.** Every `broke` that is new in this change (`base: differs`, `n/a` or `newly_reachable`) and worse than cosmetic carries `fix` in the ledger: what closes it and who owns it. `cheese.py finish` prints the list and refuses a new break without one. Pre-existing breaks go in a separate list, each with its drafted issue, not in the verdict. A finding with no owner merges unfixed. Lead with what broke; a reader should know in ten seconds whether anything matters. Don't pad the held list; it's evidence of coverage, not a finding.

Report findings; don't fix the change unless asked. A break-it pass that silently patches what it found leaves the author and reviewer unaware of the hole.

## Things that waste a pass

- **Chasing internals no one reaches.** If the only way to a hole is to hand-edit state or call a private function in an order no caller uses, it's `contrived`. Write it down once and move on.
- **Edge cases before the plain path.** Seven odd breaks around a feature, and nobody used it once normally on head and base to see that it's blank.
- **Testing only at the unit level.** The guard can hold in a unit probe and the route can still bypass it; or the unit can "break" while a layer above blocks it.
- **"Held" with no control.** See step 3.
- **Mistaking pre-existing for new.** Always run a `broke` on the base.
- **Missing access context.** For defensive security findings, document the affected access boundary and the intended control.
- **Reading ahead.** Commits pushed after the pinned head change the target and give away answers; read them only to check a break you already found.
- **Scope drift into review.** Style, naming and comments belong to the code review, not this pass.

## As the review of a change

When the project uses this skill for a core-logic review, follow its review rules.

- **Codex is a second finder.** After step 1, start the `codex-review` skill's round 1. Its candidates join this ledger as `X` rows, bucketed by the same rule. Check their bands in step 2 like your own.
- **Only the fix list blocks the merge.** Note-bucket, untested and `broke-below` rows go in the PR body as open findings. Do not fix a candidate you did not reproduce.
- **Freeze the ledger after step 6.** Once the fix list is fixed, later rounds look only at the fix commits (`codex-review` rounds 2 and 3). Do not run a fresh pass over the whole change to look for more. The one addition after the freeze is the `F` rows for each fix commit (step 4, "Rerun on every fix commit"): Codex reads the fix, and the `F` rows run it. Run `cheese.py finish` again once they are in.

## Running inside a review gate

- **Order.** Use earlier shakedown findings as candidates. Hand the confirmed breaks and coverage gaps to the next review step.
- **Shared evidence.** If the gate has an obligations ledger, use its claims, contracts, and limits as inputs. Write each probe result back into that ledger. Give the gate owner the boundary card's list of surfaces and where you verified them.
- **Artifacts.** Put the report and diagrams wherever the project’s review instructions place them. Keep links to the run folder's supporting evidence. Use the project's app launcher if one is configured.
- **Handoff.** Give the review owner the verdict, fix list, results, and links to the evidence. Draft comments or issues only as requested. Submission requires authorization.
