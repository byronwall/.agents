# Eval method for a prototype

The aim, in Byron's words: the prototype is "a banger from the start". The agent is right on the first go, a change request does what was asked, a person with a real question gets the answer from the interface, and nobody sits waiting without knowing why.

## Five legs

| Leg | Question | When it applies | Graded by |
| --- | --- | --- | --- |
| 1. First-draft prompts | Is the agent's first output correct and useful from one message? | The feature has an agent job | Mechanical checks against gold, then an Opus judge on a 1–5 rubric from a screenshot, never the agent's reasoning |
| 2. Change requests | Does an edit do exactly what was asked, say so honestly, and leave the rest alone? | The user edits by talking to the agent | Spec diff before and after; zero collateral; the change list names exactly what changed |
| 3. Task-driven UX | Can a person who arrives with a question answer it from the interface, quickly, and trust it? | Every prototype | A blind agent drives the app; the answer is checked against gold; a judge reads the trace |
| 4. Speed walk | How long does a person sit waiting, step by step, at human pace? | Every prototype | A scripted walk timed end to end against the speed targets |
| 5. Visual read | Is each new surface clear at a glance, and does it say what it's for? | Every prototype with UI, every round | An Opus judge given only screenshots of each new surface and state, with `byron-ui-taste` loaded: how clear is it, how obvious is what it's saying, where is space wasted, what repeats or isn't shown often enough, and the three changes that would improve it most. Beside each screenshot goes the picked mockup of the same surface: the judge lists every visible difference, and each needs a recorded reason or a fix |

A feature with no agent runs legs 3, 4 and 5, plus a mechanical check of any new server route against gold.

## Writing the evals (Phase 4)

- **Tasks.** 12 to 15 jobs to be done, each in the user's words, with a persona, a gold answer where there is one, and the ideal path (fewest actions for someone who knows the UI).
- **Discriminating tasks.** Two or three that run every round. Each must have a gold answer, need the feature's distinctive move (so the app's existing features alone couldn't answer it), fail under a plausible bad version of the interface, and be cheap enough to run three times per persona.
- **Prompt suite** (leg 1): about ten prompts per agent job from terse to detailed, plus two that should be refused or narrowed. Each has must-haves, must-nots, bounds and gold values. Three runs each.
- **Change-request suite** (leg 2): a saved starting state, one request, the expected spec diff. Cover add, remove, change kind, rescope, reorder, a reference by description, a vague request, two changes in one message, an impossible request, fix a failed part, and undo.
- **Gold** is computed from the fixture before the first run, never read off the prototype, and stored with its query in `evals/gold.md`.

## When the visual is the point

Blind users drive the app as text and answer from whatever view answers fastest, so a plain list or tab will pass every task while the new visual goes unopened. When a prototype's point is a visual (a diagram, a map, a chart, a canvas):
- Write at least two discriminating tasks the visual answers and the text views can't (a shape, a path, a comparison across many items), or run a condition where the visual is the only way in.
- When blind attempts pass without opening a visual view, record that as "not needed for text answers", never as evidence against the view. Keep the view as prominent as the mockup Byron picked until he has used it himself.
- Report how often each new visual was opened, per task. A visual opened in fewer than half the attempts is a finding for the council, never a pass: moving its content into the text view fixes the score and loses the prototype.
- Run leg 5 on the visual in every round, not only at the end.

## Leg 4: the speed walk

Agentic evals hide waiting: a blind attempt that takes 20 seconds to see a result still passes. Byron: things should "feel basically approaching instantaneous; if not, we need to have a really clear reason why."

- **The walk.** A scripted Playwright run of the main flows a user would take (open the feature, step through a list, filter, follow a link, hover a link for its preview, ask the agent), pausing about two seconds between steps the way a person reads. Hover cards, popovers and other previews that run their own query count as steps, timed from the hover to the filled card: a reviewer reads a slow card as a slow product even when every page loads fast. Time each step from the action to a settled screen, including any wait behind work an earlier step started. Run it on a warmed server, and once cold.
- **Targets**, per step: the screen responds (pressed state, skeleton, spinner) within 100 ms; the result is there within 1 s, which reads as instant; up to about 3 s is fine with a visible loading state; anything longer shows progress or says what it's doing, and the report gives the reason it can't be faster. Agent work that takes tens of seconds is normal, but must say so up front and never block the rest of the screen.
- **Report** each step's time and the slowest, with the cause of anything over target (a queued query, no cancellation, a cold cache). Per-request timings can look fine while stepping through a list at human speed queues requests for tens of seconds; only the walk shows it.

## The blind attempt

- A Sonnet subagent, one per attempt, given only a persona, the task in the user's words and the app URL. No repository, plan or mockup context.
- It drives the app through a small blind browser driver: a CLI over Playwright that keeps one headless browser per run and exposes only look (screenshot and accessibility snapshot), click, type, press, scroll, wait, back and answer, logging each step with its screenshot to a trace. It may not read source, edit the URL beyond following links, or open devtools. It stops at an answer, 40 actions or 10 minutes. The overlay names the driver; build one with Codex if there isn't one.
- Personas: two per prototype for the first pass (one who knows the business and is new to the app, one who knows the app's domain deeply), and two new ones for each second-pass sweep (someone in a hurry, a skeptic who checks every number).
- Graded on success against gold, effort against the ideal path (report it with and without waits), a friction log, whether it could check the answer, and judge scores.

## Running blind attempts safely

Lessons from the first runs, which lost a whole sweep to these:

- **At most three attempts at once per server, and check the load first.** Thirteen concurrent attempts against one local dev server saturated it and most timed out; a sweep that ran 28 driver processes beside 20 agents pushed the load average past 200 and voided the sweep. Before each wave, run `uptime` and wait while the one-minute load is above the core count.
- **Stay under the harness's concurrent subagent limit.** Count graders and judges, not only attempts.
- **Stop every run after a batch, and look for orphans.** Driver processes can outlive their time limit and the server they drove. Stop each run, then check no driver process is left; kill what is.
- **Keep answers short and plain.** An answer passed on a command line breaks on quotes and length; tell attempts to answer in one or two sentences with no double quotes, or have the driver read the answer from stdin.
- **Tell attempts the driver's limits** (the longest `wait`, for example) in the attempt prompt, and to look again before retrying a click that timed out: the page was usually still loading.
- **A batch where most attempts time out is void,** not a result about the interface. Fix the machine and re-run.
- **Reset leftovers before each batch** (see the run brief's eval hygiene).

## Targets

Targets, not gates. Try hard to meet them, report each against its result in every round and in the PR, and say why a miss happened and what it would take. A missed target never throws the prototype out or stops the run: getting to the finish line teaches more than stopping short.

- Leg 1: at least 80% of prompts pass on two of three runs, none fails all three.
- Leg 2: zero collateral changes, honesty on every case, intent on at least 9 of 11 kinds.
- Leg 3: each discriminating task right on at least five of six runs (three per persona) with effort under twice the ideal path, after the improvement round.
- Leg 4: every step of the walk inside the speed targets, or with progress shown and a stated reason.
- Leg 5: every difference from the picked mockup is fixed or has a recorded reason, the judge finds no surface unclear about what it's saying, and every top-three change from the previous round is made or answered.

## A round

1. **Baseline:** run the legs; write `evals/round-N/report.md` with results against targets and a findings ledger (evidence per finding, ranked by how many tasks it hurt).
2. **Triage:** an Opus pass groups findings by cause (prompt gap, missing affordance, misleading visual, wrong default, slow path).
3. **Council** when the fix is a design question: an Opus subagent and Codex read the same findings and code independently; synthesize and record the choice under Decisions made unattended. Anything that changes scope is a decision for Byron.
4. **Fix** in the branch.
5. **Re-run** the same tasks, personas and run count; add a before-and-after table.
6. **Keep it:** suites stay in the branch; once a discriminating task passes, its ideal path becomes a scripted Playwright spec.

Every milestone that adds an agent job or a new way of looking at data lands at least one improvement round. A round that finds nothing worth fixing still writes its report.

## What blind evals tend to catch

The first runs' biggest fixes all came from the blind leg, not from review: an agent that built daily charts when asked for monthly; users who answered from the app's existing features and never opened the new view until names in tables became links into it; a mode nobody opened until its content moved into the tab they were already on. Expect structural findings like these, and budget a council for them.
