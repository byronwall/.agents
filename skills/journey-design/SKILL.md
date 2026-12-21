---
name: journey-design
description: Design a change by walking named people's jobs through a srcly journeys map, today against each proposal, and let the walk find the moves the plan missed. Use for a new app with no code yet ("clean sheet"), or a change of any size to an existing app, "map the flows for this plan", "walk the jobs", "will this design work for people", "journeys for my new project", "score these options". Uses srcly-journeys for the YAML and the checks.
---

# Journey design

Design with jobs, not screens. Name the outcome a person wants. Walk their job as it works today, then through each proposal, with an estimate of the chance that they get each step right. The walk finds what the plan missed: a step nobody can do, a step that needs memory, a control nobody can see. Each of those is a small move. Byron keeps or drops each move.

This skill is the design process. The `srcly-journeys` skill holds the mechanics: the schema, the odds table, `check`, `show`, `stamp` and YAML rules. Read it, and srcly's `docs/journeys/README.md`, before you write YAML.

Run srcly as `srcly journeys …`, `uvx srcly journeys …`, or `cd ~/Projects/srcly/server && uv run srcly journeys <cmd> <repo> …`. Any folder works as the repo: it needs no code and no git.

## Pick the mode and the scale first

| Mode | When | Today's path is |
| --- | --- | --- |
| Clean sheet | No code exists for the app yet | The workaround people use now: other apps, a group text, a sheet, paper, memory |
| Change | The app exists | The path through the current code |

A new job inside an existing app is a small clean sheet. Nothing in the app does it, so model today's workaround outside the app, the same way. A today path that is only `blocked` tells nothing about what the proposal must beat.

For a change, set the scale from what the change adds, not from its line count:

| Scale | The change adds | Scenarios | Proposals | Cold reviewer |
| --- | --- | --- | --- | --- |
| S | A control, a label or a state on a screen that exists | 1–2 | 1, plus one alternative if it is cheap | No |
| M | A screen, a panel, a mode, or a new way to do an existing job | 3–5, one of them a regression | 2 options, or the plan's proposal, plus the moves the walk finds | When the result decides a build |
| L | An area, a new role, a data model that becomes plural, several milestones | 5–8 | One per milestone, chained with `uses`, plus found moves | Yes |
| None | No step changes: a refactor, performance, infrastructure | Do not walk | — | — |

For "None", run `srcly journeys files <paths>` to see which maps link the files you touch, and run `check` after the change. That is all.

A clean sheet is about L: 4–7 scenarios, 2–3 competing shapes, and a cold reviewer.

## The loop

### 1. Write the outcome

Write one sentence: `<who> can <job> <in what bound>, and knows the result is right.` Example: "The team manager fills every empty drive for the week by Tuesday night, and every parent sees the same list."

The outcome gives each scenario its `expect`. Without it, the map describes screens and scores nothing.

### 2. Pick the jobs

A scenario is one named person doing one job. Take them from this list. Use only the kinds the change touches, up to the count for its scale.

1. **The core job.** The outcome, done by the person who does it most often.
2. **The trust job.** How the person knows the answer is right. The findings walk found a tree count of 219 against 202 real findings: a wrong-result step that no screen showed.
3. **A lifecycle job.** Create, roll over, archive, share, undo: each one the change touches.
4. **The data break.** A field the request makes plural (one team becomes many), or a fixed constant the new case does not fit. Cite the field or constant on the step that breaks. In a clean sheet, write the scenario that tests the plural case: two teams, two households, two repos.
5. **The regression job** (change mode, M and up). An existing job that crosses a screen the change touches. A busier screen lowers the odds on jobs that never asked for the change.
6. **The first-time job** (clean sheet, or a change that adds a role). The same core job by someone who just arrived. Mark what nobody told them with `hidden` and `told: false`.
7. **The no-win job.** A job that stays hard or blocked after every proposal. It draws the scope line. Say in its `story` what the proposals leave out. If every scenario improves, the map describes the proposals, not the product.

Write `who` as a role with a stake and a rhythm ("The team manager, Monday night, after two parents dropped out"). Write `question` in their words. Write `expect` as what they should end up saying, and where it shows.

### 3. Walk today

**Change mode.** Walk each job through the current code, by the `srcly-journeys` loop: surfaces from routes, labels from the code, `show --route` before each path, `blocked` and `wrong-result` steps with a `cite` to the code that breaks them.

If the repo already has a map, add your scenarios to it. If that map is stale, run `diff` and fix only the surfaces your scenarios stand on. Name the rest in the report; do not spend the walk on another map's backlog.

**Clean sheet.** See [Clean sheet](#clean-sheet) below. Today's surfaces are the outside tools.

### 4. Write the proposals

One file per proposal in `docs/journeys/<map>/`, as `srcly-journeys` step 8 says. Each proposed step has `adds`. Each new screen and each `work` item has an `effort` with a reason that names the server, migration and data work, not only the screen.

- **Change, S:** one proposal. Add a cheap alternative only when a real choice exists.
- **Change, M:** two options that differ in where the job starts or what object it acts on, not in styling. Or the plan's proposal, when the plan is settled.
- **Change, L:** one proposal per milestone of the plan, chained with `uses`, so `show`'s build order matches the plan's order. Name the code each one reshapes with `touches` and `concepts`, so srcly measures its size.
- **Clean sheet:** 2–3 competing shapes. See below.

### 5. Walk each proposal cold, and find the moves

This step makes the skill worth running. Score each proposed path by these rules:

- **Same start.** A proposed path starts where today's path starts: the same surface, and what the person knows. If today starts in the group text, the proposal starts there too, and getting into the new screen is a step.
- **Same scale.** Take each `p` from the odds table, and name the row in `why`. The same control gets the same `p` on every path. A proposal scored warm, against today scored cold, wins by bias.
- **Told only if the plan tells.** A new control that nothing on screen shows is `hidden` with `told: false`, unless the proposal adds the hint. Put the hint in `adds`.
- **Uptake stays out of `p`.** A new feature gets `uptake: {aware, chooses, source: estimate}`.

Then read every step of every proposed path, and today's paths too. Ask "what is the smallest move that removes this step or lifts it?" at each step that has:

- `p` under 0.85
- a think verb (`Recall`, `Work out`, `Decide`) or `Wait`
- a `Scroll` to a target below the fold
- a tally by hand
- `hidden` with `told: false`
- two steps on one surface that one control could join
- a wrong turn

Write each move as its own small proposal that `uses` the proposal it improves. Start the file with `# Found by walking <scenario id>: <one line>`. Give it a `work` item or a screen with an `effort`. Do not fold a found move into the base proposal: Byron keeps or drops each one on its own.

A move that lifts today's path without the plan is a cheap win. Write it with no `uses`.

The findings walk found three moves this way: a count on the Findings tab, a picked rule driving the tree's counts, and a Run button above the cut line. Byron kept all three.

### 6. Check and read the scorecard

```bash
srcly journeys check <repo> --map docs/journeys/<map>.yaml --verbose
srcly journeys show <repo> --map docs/journeys/<map>.yaml
srcly journeys show <repo> --map docs/journeys/<map>.yaml --scenario <id>
```

Fix every error and warning, as `srcly-journeys` step 10 says. Then read:

- the `Decision:` line of each scenario
- points per unit of work for each proposal and each found move
- the hardest step today, and whether a proposal removes it
- the no-win scenario: it must still be hard

Suspect your scores when every proposed path is 0.9 or more and every today path is 0.3 or less. Read the proposed steps again under the same-start and same-scale rules.

Open the view (the URL that `show` prints) and look at it. A check can pass while a title splits in two.

### 7. Get a cold review (M with a build at stake, L, clean sheet)

Start a subagent that has not read the plan. Give it the map, the proposals, and the code or the evidence notes. Ask it to rescore every step from the odds table, to check every `cite`, and to name the step where it disagrees most. Do not give it your reasons. Fold in what it proves. The findings walk's reviewer corrected cites and odds and added three jobs.

### 8. Bring Byron the decisions

Start with Problem / Solution / First step. Then give:

- A scorecard: one row per scenario, with today's outcome and odds, the best proposal's, and the change.
- Each found move as a decision: what it adds, the step it lifts and by how much, its effort, points per unit. Ask which to keep, in one pick-any question.
- The no-win scenario, and what it leaves out.
- The weakest numbers: each `p` with no table row behind it, each guess in an evidence note, and every `uptake` figure. Say they are estimates.
- The warnings you left, and why.

### 9. Fold back

- Put each kept move into the plan or the shape brief (`software-design-sleuth`'s `docs/intent/<slug>/`), and into the task's work breakdown.
- Delete the files of dropped moves. Record what was dropped, and why, in the task's updates.
- `stamp` the map, and commit the map, its proposals and the lock together.
- When a proposal ships, move its screens and paths into the map as today: link their `files`, remove `status: proposed`, take labels from the code, and `check` again.

Run this skill after `software-design-sleuth`'s shape step, so the found moves land in the plan before it is written. Run it again on the plan's milestones when the plan is L.

## Clean sheet

No code exists, so nothing can be linked or cited in code. The map still works, and `check` reports "not linked to code".

### Where the files go

Use the new project's folder: `docs/journeys/<app>.yaml`, `docs/journeys/<app>/` for proposals, and `docs/research/` for evidence. If no folder exists yet, use the planning task's folder as the repo path (`tasks/TASK-NNNN/journeys/`, with `docs/` inside it).

### Today is the workaround

The map file holds today: the tools the people use now. Put them in one group, `outside: What they use now`. Name each by what the person calls it ("Team group text", "Snack sheet", "The calendar on the fridge"). Their moves are what the person does: "the sheet link", "a screenshot into the text".

This baseline is what the new app must beat, at launch and for good. People keep the group text until the app is clearly shorter. Without the baseline, a proposal scores against nothing and every shape looks worth building.

### Evidence replaces code

Write what you know about today in `docs/research/<source>.md`: one note per source (an interview, an observed week, Byron's own experience, a competitor app's screenshots). Give each fact a short CamelCase anchor word in the text, such as `NoReply`. A `blocked` or `wrong-result` step cites it as `docs/research/<source>.md::NoReply`, and `check` resolves the word.

Do not invent evidence. When a fact is a guess, the note says `Guess:` before it, and the report lists it.

### Steps fail for other reasons outside an app

The odds table measures finding a control. Workaround steps fail on other things: waiting for another person, remembering last week, copying between tools, adding up by hand. Model them:

- Add `Wait` to the map's verbs: `verbs: {Wait: {does: "Wait for another person to answer", kind: think}}`.
- Use `Recall` and `Work out` for memory and arithmetic, and the table's tally row (0.05 or less) for more than five rows by hand.
- These rows have no table figure. Estimate them from the evidence, name the evidence in `why`, and list them as the weakest numbers.
- Mark a step that only costs time with `outcome: friction`.

### Competing shapes

Write 2–3 shapes of the app as separate proposals. Each shape covers every scenario. Shapes differ in the main object, or in where the job starts: a week board, a list of open slots, a message bot inside the group text. Do not write three stylings of one screen.

- Prefix each shape's screen ids so they do not clash: `p_board_week`, `p_list_open`, `p_bot_ask`. srcly refuses one id in two proposals.
- Put work every shape needs (accounts, the data store, notifications) in a `core` proposal as `work` items, and give each shape `uses: [core]`. The core is then counted once.
- Labels have no code to match yet. Write them as the screen should say them, in the person's words. They are the copy spec for the build.
- The first step of every shape starts in the outside tool, where today starts. Getting people from there into the app is a step, and often the hardest one.

### Uptake decides a clean sheet

A new app's largest risk is that people do not move to it. Give the first app step of each shape `uptake: {aware, chooses, source: estimate}`. For an app with two sides (a manager and the parents), write a scenario for the other side's job too. If the parents stay in the group text, the manager's board is empty. The shape that asks the other side for the least often wins.

### Pick a shape, then find the first build

After the walk and the cold review, the scorecard ranks the shapes. The chosen shape's build list (`show`, "Proposed surfaces", by points per unit) gives the first build: the fewest screens that bring the core job and the trust job to even odds or better. Name that set in the report as the first slice.

When the first code lands, link the built screens' `files` and move them into the map as today. Keep the outside surfaces: they stay the baseline that the app competes with.

## What goes wrong

- Screens first. The map then lists screens and no job. Write the outcome and the jobs first.
- `who: a user`. Name the role, the stake and the moment.
- Every scenario improves. Add the no-win job, or the map describes the proposals.
- A proposal that starts on its own new screen. It skips the step of getting there.
- A proposal scored at 0.95 everywhere. Name the table row for each step.
- Uptake folded into `p`. Keep it in `uptake`.
- Found moves folded into the base proposal. Byron cannot keep or drop them one by one.
- Invented evidence in a clean sheet. Label every guess.
- A stale map fixed whole before the walk. Fix only the surfaces your jobs cross.

## Report

Use the step 8 list. Add the paths of the map and the proposal files, the view URL, the commit, and what the skill could not settle.
