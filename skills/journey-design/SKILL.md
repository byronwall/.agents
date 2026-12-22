---
name: journey-design
description: Design a change by walking named people's jobs through a srcly journeys map, today against each proposal, with the chance and the time each step costs, and let the walk find the moves the plan missed. Use for a new app with no code yet ("clean sheet"), or a change of any size to an existing app, "map the flows for this plan", "walk the jobs", "will this design work for people", "journeys for my new project", "score these options". Uses srcly-journeys for the YAML and the checks.
---

# Journey design

Design with jobs, not screens. Name the outcome a person wants. Walk their job as it works today, then through each proposal, with an estimate of the chance that they get each step right and the time each step costs them. The walk finds what the plan missed: a step nobody can do, a step that needs memory, a control nobody can see. Each of those is a small move. Byron keeps or drops each move.

This skill is the design process. The `srcly-journeys` skill holds the mechanics: the odds table, `check`, `show`, `stamp`. Read it and srcly's `docs/journeys/README.md` before you write YAML. [example/](example/) is a small clean-sheet map that passes `check --strict`: copy its shape.

Run srcly as `srcly journeys …`, `uvx srcly journeys …`, or `cd ~/Projects/srcly/server && uv run srcly journeys <cmd> <repo> --map docs/journeys/<map>.yaml`. Always pass the folder as `<repo>`. Any folder works: it needs no code and no git.

## Pick the mode and the scale first

| Mode | When | Today's path is |
| --- | --- | --- |
| Clean sheet | No code exists for the app yet | The workaround people use now: other apps, a group text, a sheet, paper, memory |
| Change | The app exists | The path through the current code |

A new job inside an existing app is a small clean sheet. Nothing in the app does it, so model today's workaround outside the app, as [Outside tools](#outside-tools-and-steps-that-are-not-clicks) says. A today path that is only `blocked` tells nothing about what the proposal must beat.

For a change, set the scale from what the change adds, not from its line count:

| Scale | The change adds | Example | Scenarios | Proposals |
| --- | --- | --- | --- | --- |
| S | A control, a label or a state on a screen that exists | A "Check-in due" filter on the Tasks page | 1–2 | 1, plus a cheap alternative if a real choice exists |
| M | A screen, a panel, a mode, or a new action on an existing job | That filter plus a Nudge action on each row | 3–6, one a regression | 2 options, or the plan's proposal, plus found moves |
| L | An area, a new role, a data model that becomes plural, several milestones | A findings view with its own route, rules and counts | 5–8 | One per milestone, chained with `uses`, plus found moves |
| None | No step changes: a refactor, performance, infrastructure | — | Do not walk | — |

For "None", run `srcly journeys files <paths>` to see which maps link the files you touch, and run `check` after the change.

A clean sheet is about L: 4–7 scenarios, the smallest-change shape plus 2–3 app shapes, and a cold reviewer.

Scenario counts are a guide. A cold reviewer runs for L, for a clean sheet, and for M when the result decides a build.

## The loop

### 1. Write the outcome

Write one sentence: `<who> can <job> <in what bound>, and knows the result is right.` Example: "The team manager fills every empty drive for the week by Tuesday night, and every parent sees the same list."

The outcome gives each scenario its `expect`. Without it, the map describes screens and scores nothing.

### 2. Pick the jobs

A scenario is one named person doing one job. A request with two verbs ("nudge or close each one") is two scenarios: `show` compares the best path of each kind, so a scenario with two jobs compares the wrong paths.

Take jobs from this list. Use only the kinds the change touches.

1. **The core job.** The outcome, done by the person who does it most often.
2. **The trust job.** How the person knows the answer is right. The findings walk found a tree count of 219 against 202 real findings: a wrong-result step that no screen showed.
3. **A lifecycle job.** Create, roll over, archive, share, undo: each one the change touches.
4. **The data break.** A field the request makes plural (one team becomes many), or a fixed constant the new case does not fit. Cite the field or constant on the step that breaks. Count the real records too: the check-in dry run found that 9 of 11 waiting tasks would be due on day one, because 10 had no date. A list of 9 is a different design from a list of 3. In a clean sheet, the plural case often shows as a `work` item in `core`, not as a failing step: say so in the report.
5. **The regression job** (change mode, M and up). An existing job that crosses a screen the change touches. A busier screen lowers the odds on jobs that never asked for the change.
6. **The first-time job** (clean sheet, or a change that adds a role). The same core job by someone who just arrived. Mark what nobody told them with `hidden` and `told: false`.
7. **The upkeep job.** For each record a path reads (a row, a status, a saved sentence), the job that writes it. When one option writes it by hand and another writes it on its own, walk that job with its own `_runs`. Without it, a hand-kept sheet looks free on every job that reads its rows: in the job-hunt map, logging each attempt cost the spreadsheet about 20 minutes a month and the web app 30 seconds.
8. **The no-win job.** A job that stays hard or blocked after every base proposal. It draws the scope line. Say in its `story` what the proposals leave out. If every scenario improves, the map describes the proposals, not the product. A found move may later lift it; if Byron keeps that move, name a new no-win job or say in the report that none is left.

A job that two people share (a parent taps "Can't make it", then the manager covers the drive) is two scenarios, one per person. Name the other scenario in each `story`. The first person's uptake limits the second person's result: say so in the report.

Write `who` as a role with a stake and a moment ("The team manager, Monday night, after two parents dropped out"). Write `question` in their words. Write `expect` as what they should end up saying, and where it shows. Every path in a scenario ends at its `expect`. A today path that stops short scores too high.

### 3. Walk today

**Change mode.** Walk each job through the current code, by the `srcly-journeys` loop: surfaces from routes, labels from the code, `show --route` before each path, `blocked` and `wrong-result` steps with a `cite` to the code that breaks them.

Add your scenarios to an existing map only when its surfaces are the ones your jobs cross. Otherwise write a new map in the same `docs/journeys/` folder. When the map you add to is stale, run `diff` and fix only the surfaces your scenarios stand on. Name the rest in the report.

**Clean sheet.** Today's surfaces are the outside tools. See [Clean sheet](#clean-sheet).

After the walk, write the map's `gaps:`: what today's paths show is broken, one short title each, as a block list. Proposals `close` them.

**A dense app.** When the app shows several panes at once, also describe the whole window with a `viewport:` block (`srcly-journeys`, "describe the whole window"; it needs a srcly whose journeys README has "A whole viewport"). Each finding is a candidate gap: a pick the next view drops, a gesture with two results, a right-click that works in one pane only. Clean sheets and page-by-page apps skip it.

**Power users.** When the app has or could have shortcuts, a context menu or a command palette, walk each core job a second time with `user: power`. A proposal can be right for power users only; `show` says so.

### 4. Write the proposals

One file per proposal in `docs/journeys/<map>/`. Each one has:

- `proposal:` a title, and `summary:` one sentence on what changes for the person.
- `closes:` gap titles, copied from the map's `gaps:`.
- `uses:` other proposals by **file name without `.yaml`**, not by title.
- `surfaces:` new screens with an `effort` and a reason that names the server, migration and data work, not only the screen.
- `transitions:` every new move its paths walk. A step onto a new screen with no move to it is `missing-move`.
- `work:` work that adds no screen, with an `effort`.
- `paths:` keyed by scenario id. Each step has `adds`. A step that repeats today's step has `adds: Exists today`.

**Break each new screen into the parts people use.** A proposed surface is the unit the graph draws and the build list prices. One surface for a whole new page draws one box with every step on it, and prices the page as one L. Give each part that a person would name, and that a step lands on, its own surface: a resume preview, a match list, a fit check, a pending list. Title it `<page> › <part>` ("My matches › Fit check"), keep a small surface for the page itself where the person lands, and label each move between parts with the control. Give each part its own `effort`, so the build list ranks features, and a found move can name the part it changes. Split when a path takes three or more steps on one new surface, or when its controls serve different scenarios. The job-hunt walk's "My matches" held steps 2–7 of one path in one box; split into four parts, the graph showed the route through the product and the build list priced each feature.

What to write, by mode and scale:

- **Change, S:** one proposal. Add a cheap alternative only when a real choice exists.
- **Change, M:** two options that differ in where the job starts or what object it acts on, not in styling. Or the plan's proposal, when the plan is settled.
- **Change, L:** one proposal per milestone of the plan, chained with `uses`, so `show`'s build order matches the plan's order. Name the code each one reshapes with `touches` and `concepts`, so srcly measures its size.
- **Clean sheet:** the smallest-change shape, then 2–3 app shapes. See [Clean sheet](#clean-sheet).

### 5. Walk each proposal cold, and find the moves

This step makes the skill worth running. Score each path by these rules:

- **Same trigger.** A proposed path starts at the same moment and with the same knowledge as today's path. If today starts with the manager opening the group text, the proposal starts there too, and getting into the new screen is a step. A push (a text, an email, a notification) can start a path: the first step reads it where it lands, and whether the person notices it goes in `uptake.aware`, not in `p`.
- **Same scale.** Take each `p` from the odds table and name the row in `why`. The same control gets the same `p` on every path. A proposal scored warm, against today scored cold, wins by bias. A new control in a toolbar of more than four controls takes the secondary-control row (0.85), not the own-words row.
- **Hidden means no sign.** `hidden` is only for a move the screen gives no sign of: a shortcut, a gesture, a hover, a typed command. A visible text or button is never `hidden`. A hidden move is `told: false` unless the proposal adds the hint; put the hint in `adds`.
- **Uptake stays out of `p`.** A new feature gets `uptake: {aware, chooses, source: estimate}`. Today's habits work the same way: "parents rarely open the sheet" is `uptake` on today's sheet step. `show` labels every uptake line "after launch"; on a today path read it as "the share who do this now".
- **Outcomes.** `wrong-result` is a screen that contradicts what the person asked or was told. `friction` is a step that works but costs effort or time. `blocked` is a step nothing does.
- **Effort.** Give each step `_time` (active time for one try) and each wait `_wait`; give the scenario `_runs`. Mark setup `_once: true`. See [Effort](#effort).

Then read every step of every proposed path, and today's paths too. Ask "what is the smallest move that removes this step or lifts it?" at each step that has:

- `p` under 0.85
- a think verb (`Recall`, `Work out`, `Decide`) or `Wait`
- a `Scroll` to a target below the fold
- a tally by hand
- `hidden` with `told: false`
- two steps on one surface that one control could join
- a wrong turn

Write each move as its own small proposal that `uses` the proposal it improves. Copy each step it repeats from the base whole, `uptake` and `_time` included: the example's nudge move dropped the board's uptake once, and looked better than it was. Put the scenario id and step in its `summary` ("Found by walking fill_week step 4: …"): `show` and the view print the summary, not YAML comments. Give it a `work` item or a screen with an `effort`. Do not fold a found move into its base proposal: Byron keeps or drops each one on its own. A move that fits several shapes is one file, on the shape you recommend; say which other shapes it fits in `summary`.

A move that lifts today's path with no base is a cheap win. Write it with no `uses`.

The findings walk found three moves this way: a count on the Findings tab, a picked rule driving the tree's counts, and a Run button above the cut line. Byron kept all three.

### 6. Check and read the scorecard

```bash
srcly journeys check <repo> --map docs/journeys/<map>.yaml --verbose
srcly journeys show <repo> --map docs/journeys/<map>.yaml --proposal today
for id in <each proposal file name>; do srcly journeys show <repo> --map docs/journeys/<map>.yaml --proposal "$id"; done
srcly journeys show <repo> --map docs/journeys/<map>.yaml --scenario <id>
```

Fix every error and warning, as `srcly-journeys` says under "Check, then stamp". Then read:

- **Each proposal on its own.** Plain `show` is the All view: it keeps the best path of any proposal for each scenario. It hides the comparison between shapes, and it hides a regression that one proposal causes. Read every proposal with `--proposal <id>`.
- **`proposal no better than today`.** srcly prints it when a proposal does not lift a scenario. It can mean the proposal is weak, or that today's path stops short of the `expect`.
- **Points per unit.** A proposal that `uses` a base counts the base's units, so a cheap found move on a large base reads low. Judge a found move by its own effort and its own lift.
- **`core` prints 0 points.** Judge it by the shapes that use it.
- The `Decision:` line of each scenario, the hardest step today, and whether a proposal removes it.
- The no-win scenario: it must still be hard after the base proposals.
- **Losses.** srcly's points add a proposal's gains and leave out the scenarios it makes worse. Read each scenario's row under `--proposal <id>`, and report every loss beside the gains. The job-hunt walk's spreadsheet option gained 83 points and lost 14 on claim checks, which the points did not show.
- **Effort.** Run `uv run --with pyyaml python ~/.agents/skills/journey-design/effort.py <repo> docs/journeys/<map>.yaml`. It prints each path's odds, active time per run with failed tries repeated, think minutes, tool switches, setup, wait, and minutes a month, mixed by uptake. It stops on a value it cannot read and on a think step with no time. Two options at the same odds often differ most here.

Suspect your scores when every proposed path is 0.9 or more and every today path is 0.3 or less. Read the proposed steps again under the same-trigger and same-scale rules.

Test the weakest number. Move the lowest-confidence `p` on the winning path by 0.2 each way and run `show` again. Say in the report whether the ranking holds.

Open the view (the URL that `show` prints) when you can serve it. A check can pass while a title splits in two. When you cannot, say so; `show --scenario` covers the text. An installed srcly can carry an older client with no Journeys view; serve from the `~/Projects/srcly` checkout then.

### 7. Get a cold review

Start a subagent that has not read the plan. Give it the map, the proposals, the odds table, and the code (change mode) or the evidence notes (clean sheet). Do not give it your reasons. Ask it to:

- rescore every step from the odds table and the house priors, and name the step where it disagrees most
- check every `cite`, and in a clean sheet every `Guess:` a score rests on
- check the same-trigger rule on each proposed path's first step
- find a step that assumes a record, a setup or a habit that no earlier step creates (the job-hunt reviewer found a path that assumed every interrupted application already had a pending record)
- re-time the steps from the time priors, and report the spread: if two people's times differ by more than the gap between options, time cannot decide the choice
- name a job the map left out

Fold in what it proves. The findings walk's reviewer corrected cites and odds and added three jobs.

### 8. Bring Byron the decisions

Start with Problem / Solution / First step. Then give:

- A scorecard: one row per scenario, with today's outcome and odds, and each proposal's from `--proposal <id>`. Add active time per success and wait from `effort.py`, and each proposal's losses.
- Each found move as a decision: what it adds, the step it lifts and by how much, its own effort. Ask which to keep, in one pick-any question.
- How much of each shape's lift the smallest change or a cheap win already gets, and which scenarios only the shape lifts.
- The no-win scenario, and what it leaves out.
- The weakest numbers: each `p` with no table row, each house prior, each `Guess:` a score rests on, every `uptake` figure, every `_time` and `_wait`, and the result of the weakest-number test. Say they are estimates.
- The first step that measures: a short test with real people that records each step's success and time. Its figures replace the estimates in `p`, `_time` and `_wait`.
- The warnings you left, and why.

### 9. Fold back

- Put each kept move into the plan or the shape brief (`software-design-sleuth`'s `docs/intent/<slug>/`), and into the task's work breakdown.
- Delete the files of dropped moves. Record what was dropped, and why, in the task's updates.
- `stamp` the map, and commit the map, its proposals and the lock together. In a folder inside another repo (a planning task folder), the lock records that repo's commit; that is expected.
- When a proposal ships, move its screens and paths into the map as today: link their `files`, remove `status: proposed`, take labels from the code, and `check` again.

Run this skill after `software-design-sleuth`'s shape step, so the found moves land in the plan before it is written. Run it again on the plan's milestones when the plan is L.

## Clean sheet

No code exists, so nothing links to code. `check` still works; it counts the cited evidence notes as linked files, and an edit to a note marks the steps that cite it stale.

### Where the files go

Use the new project's folder: `docs/journeys/<app>.yaml`, `docs/journeys/<app>/` for proposals, and `docs/research/` for evidence. If no folder exists yet, use `tasks/TASK-NNNN/journeys/` in the planning workspace, with `docs/` inside it. Skip `touches` and `concepts`: srcly measures them only at a git root with code.

### Today is the workaround

The map file holds today: the tools the people use now, in one group, `outside: What they use now`. Name each by what the person calls it ("Team group text", "Drive sheet"). Their moves are what the person does: "the sheet link", "a screenshot into the text". When today has several start tools, each path starts in the tool that person opens first for this job.

This baseline is what the new app must beat, at launch and for good. People keep the group text until the app is clearly shorter. Without the baseline, a proposal scores against nothing and every shape looks worth building.

### Evidence replaces code

Write what you know about today in `docs/research/<source>.md`: one note per source (an interview, an observed week, Byron's own experience, a competitor's screenshots). Give each fact a short CamelCase anchor word, such as `SlowReplies`. A step cites it as `docs/research/<source>.md::SlowReplies`, and `check` resolves the word.

Do not invent evidence. When a fact is a guess, write `Guess:` before it, and the report lists it.

### Shape 0: the smallest change to today's tools

Before any app shape, write the cheapest change to the tools people already use: a formula line at the top of the sheet, a shell alias, a pinned message, a saved search. Both clean-sheet dry runs found one that rivalled the app: a `mine` alias took the morning triage from 3% to 83% for one unit of work, the same odds as a terminal shape that cost 11 units. If shape 0 gets most of the lift, say so first. The app must then earn its cost on the scenarios that shape 0 does not lift.

### App shapes

Write 2–3 shapes of the app as separate proposals. Shapes differ in the main object, or in where the job starts: a week board, a list of open slots, a bot inside the group text, a terminal digest, an agent chat. Do not write three stylings of one screen.

- Each shape covers every scenario it changes. A shape that leaves a scenario out is read against today for it; say so in the report.
- Prefix each shape's screen ids so they do not clash: `p_board_week`, `p_list_open`, `p_bot_ask`. srcly refuses one id in two proposals.
- Put work every shape needs (accounts, the data store, notifications) in a `core` proposal as `work` items, and give each shape `uses: [core]`. The core is then counted once.
- Put each shape's screens in a group named for the shape's kind (`app`, `terminal`, `agent`). The scorecard puts every proposal path in the PROPOSED column, whatever its `kind`; the group and the ids show the modality.
- Labels have no code to match yet. Write them as the screen should say them, in the person's words. They are the copy spec for the build.
- An agent or bot shape needs an estimate for "the agent's answer is right". The table has no row for it: label it, and list it in the weakest numbers.

### Uptake decides a clean sheet

A new app's largest risk is that people do not move to it. Give each shape's first app step `uptake: {aware, chooses, source: estimate}`.

- **Two sides** (a manager and the parents): write the other side's job as its own scenario. If the parents stay in the group text, the manager's board is empty. The shape that asks the other side for the least, least often, wins.
- **One side** (a tool for one person): name what that person depends on and does not control: their own habit (`uptake` against the way they use now), a data source that can be stale or partial, an agent or a service that must behave. Write a scenario for each one a shape can fail on.

### Pick a shape, then find the first build

After the walk and the cold review, read each shape with `--proposal <id>` and set the scorecards side by side. The chosen shape's build list (`show --proposal <id>`, "Proposed surfaces", by points per unit) gives the first build: the fewest screens that bring the core job and the trust job to even odds or better. Name that set in the report as the first slice.

When the first code lands, link the built screens' `files` and move them into the map as today. Keep the outside surfaces: they stay the baseline that the app competes with.

## Outside tools, and steps that are not clicks

The odds table measures finding a control. Steps outside an app fail on other things: waiting for another person, remembering last week, copying between tools, adding up by hand. This applies in a clean sheet and to any job in a change that leaves the app (a nudge sent in Slack, a reply by email).

- `Wait` is not a default verb. Declare it: `verbs: {Wait: {does: "Wait for another person to answer", kind: think}}`. A map's `verbs:` adds to the defaults; it does not replace them. `Recall`, `Work out` and `Decide` are defaults.
- Use the table's tally row (0.05 or less) for more than five rows by hand, and its "pick one of many rows the screen does not mark" row (0.4 or less) for a search through a list by eye.
- Mark a step that only costs time with `outcome: friction`.
- The table has no rows for the rest. Use these house priors so that two runs score the same step the same way. They are agreed defaults for consistency, not research. Name the prior in `why`, move it with evidence, and list each one in the weakest numbers.

| Step outside an app | House prior |
| --- | --- |
| One named person answers in time | 0.7 |
| Someone in a group answers in time | 0.5 |
| Recall a fact, with a cue on screen | 0.6 |
| Recall a fact, with no cue | 0.3 |
| Copy one item between two tools by hand | 0.8 |
| Type a command the person uses each week | 0.9 (the known-shortcut row) |
| Recall a flag or command used once | 0.3 |

## Effort

Odds say whether a person gets through. Effort says what it costs them: two options with the same odds can differ a lot in time. ISO 9241-11 names both, effectiveness and efficiency.

### What to record

srcly skips keys that start with `_`, so these pass `check --strict`. They do not show in the view yet; real srcly fields are TASK-0194 W7.5.

| Field | On | Means |
| --- | --- | --- |
| `_time: 2m` | step | The person's active time for one try: eyes, hands and head. Units s, m, h, d, w. |
| `_wait: 1d` | step | Elapsed time while the job sits with someone else, for one round. Not effort, but it decides whether the outcome's bound holds. |
| `_each: 4` | step | The step repeats per item (four dates, twelve listings); its time is multiplied. Write `p` for all the items together, as srcly reads it. |
| `_once: true` | step | Setup paid once (an account, an upload, a first import). Reported apart, never multiplied by runs. |
| `_fail: restart` | step | What a failure costs. `retry` (default): the step is tried again. `restart`: the work before it is lost too (a form that times out). `stop`: the job ends (a missed deadline). |
| `_runs: 3/week` | scenario | How often the job happens: per day, week or month. |

Give `_time` as the time for one try, and let `p` carry the failures. Do not do both: a search that takes 20 minutes because it fails often is either 5 minutes at p 0.4, or 20 minutes at p near 1, never 20 minutes at 0.4.

### What the script reports

`effort.py` reports these per path, and gives no single figure:

- **Per run:** active time, with failed tries repeated. A step costs `t / p` under `retry`. A missed click repeats the click, not the whole path.
- **Think:** the minutes on `Recall`, `Work out`, `Decide` and `Wait` steps: how hard the job feels, not only how long. Give a judging step a think verb (`Read, Decide` for "find a role I could do"), or this figure reads 0 where the hardest minutes are.
- **Switches:** moves between tools. Each one costs a moment to find your place again.
- **Setup:** once, apart.
- **Wait:** elapsed, per round.
- **Month:** per run × runs. For a proposal with `uptake`, the figure in brackets mixes in today's best path for the people who do not move. That is the saving you can expect, not the saving for those who move.

A think step with no `_time` stops the script: the minutes are in those steps. Other untimed steps count 3 seconds.

### Time priors

Read the figure for one try. The click and type rows round the Keystroke-Level Model (Card, Moran and Newell, 1980). The reading rate is from Brysbaert (2019), a review of silent reading rates. The rest are agreed defaults for consistency, not research. Name the prior in `why`, and list each one in the weakest numbers.

| Step | Time for one try |
| --- | --- |
| Click a visible control | 3s (KLM) |
| Type a short name or a search | 5s (KLM) |
| Read a labelled value | 3s |
| Read prose | about 240 words a minute (Brysbaert 2019) |
| Judge one item against a list of criteria | 1m |
| Scan a list of about 20 rows for one item | 30s |
| Write a short message | 1m |
| Write a paragraph answer or a claim | 5m |
| Copy one item between two tools by hand | 30s |
| Tally rows by hand | 10s a row |
| Search mail or chat history for one item | 3m |
| Recall a fact with no cue | 2m |
| Set up a new tool or account | 10m, `_once` |

Wait has no default: take it from the evidence ("most replies come the next evening"), and mark it `Guess:` when you have none. Seconds matter on a job that runs daily or more: 6 seconds saved 50 times a day is about 2 hours a month. Time the short steps of such a job too.

## YAML that parses

- Write steps in block style, one key per line, as [example/](example/) does. Flow style (`{at: x, do: y}`) breaks on an unquoted `?`, `:`, `#` or comma, and a parse error refuses the whole map with no other report.
- Quote every `do`, `see` and `why` value. A generator that writes steps with `json.dumps` is fine for a large map; set `adds: Exists today` on repeated steps there.
- `at` is the surface the step arrives at. A path's first step reads or acts on its start surface. Paste `show --route <from> <to> --yaml` to start a path; it prints this shape.
- Keep proposed screens and paths in proposal files. Inline in the map, a proposed path on a proposal's screen is `unknown-surface`.

## What goes wrong

- A control argued away because another control could hold its action. Several routes to one result are a choice for different people. Compare where each works, its hint and its steps, and keep both.
- Screens first. The map lists screens and no job. Write the outcome and the jobs first.
- `who: a user`. Name the role, the stake and the moment.
- One scenario that holds two jobs. Split it.
- Every scenario improves. Add the no-win job, or the map describes the proposals.
- A proposal that starts on its own new screen. It skips the step of getting there.
- A proposal scored at 0.95 everywhere. Name the table row for each step.
- Shapes ranked from the All view. Read each with `--proposal <id>`.
- No smallest-change shape. The app is then compared only with the worst version of today.
- Uptake folded into `p`. Keep it in `uptake`, today's habits too.
- Odds with no effort. A smallest-change option often ties an app on odds and loses on minutes a month, or the other way round. Time every think step and every step over a few seconds.
- Setup charged every run. Mark it `_once`.
- A hand-kept record with no upkeep job. The option that keeps it looks free.
- Found moves folded into the base proposal. Byron cannot keep or drop them one by one.
- One box for a whole new page. Split it into the parts people use, each with its own effort.
- Invented evidence in a clean sheet. Label every guess.
- A stale map fixed whole before the walk. Fix only the surfaces your jobs cross.

## Report

Use the step 8 list. Add the paths of the map and the proposal files, the view URL, the commit, and what the walk could not settle.
