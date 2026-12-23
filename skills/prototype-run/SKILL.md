---
name: prototype-run
description: "Byron's end-to-end playbook for UI prototypes, one feature or a \"wave\" of several, in any app: mockups, shaping, unattended build with evals, 10x/100x passes, review handoff, real PRs. Use for \"prototype\", \"run a prototype\", \"Wave N prototypes\", \"mock it up and build it\", even unnamed."
---

# Prototype run

A general recipe for taking a UI idea from intent to a working, measured, reviewable prototype. Byron's summary: Software Design Sleuth, ask questions, do mockups, give feedback, go implement, a 10x and a 100x pass, an eval process, document it all in an artifact, then his feedback improves both the prototype and the process.

Byron's part is small and fixed: name the scope, answer questions by voice-over, react to mockups by voice-over, approve the shape, and record feedback on the result. Everything else runs unattended. Every item under [Things Byron should never have to say](#things-byron-should-never-have-to-say) is something he once had to type by hand; doing it by default is the point of this skill.

## The local overlay

This skill is app-agnostic. The concrete facts of an app and a workspace live in a local overlay that isn't part of the skill: how to get a checkout and start a server, whether two servers can share data, the fixture, the design rules, the planning workspace's scripts, and a feedback log of process lessons from earlier runs.

Before Phase 0, look for it: the workspace's `AGENTS.md` or `CLAUDE.md` names the overlay folder when there is one. Read its index, the setup file for the target app, and its feedback log. Wherever this skill says "the app", "the server", "the fixture" or "the workspace's task script", use the overlay's values. When there's no overlay, write the same facts into the coordinating task in Phase 0, and keep process lessons there.

## Roles and threads

A run is several sessions, never one. The thread that receives Byron's request is an orchestrator: it spawns and coordinates and does no major work inline.

| Thread | Model | Phases | Holds |
| --- | --- | --- | --- |
| Design session, one per prototype | Opus | 1 to 4 | The prototype's task: intent, mockups, shape, plan, evals |
| Mockup builder, one subagent of the design session per round, when the directions share one painter | The workspace's routing row for mockup builds; otherwise Opus | 2 and 3 | That round's mock module in the scratch checkout and its screenshots; returns paths and notes, never writes the task |
| Fixture session, one per run (only when needed) | Opus | 5, then refreshes on request | The fixture, and the base branch if there is one |
| Run orchestrator, one per run | Opus | 5 to 11 | The coordinating task: run brief, run log, heartbeat, summary |
| Build session, one per milestone per prototype | Opus | 6 to 8 | Its milestone on the prototype's branch; Run state and decisions in the task |
| Page builder, one subagent per explainer page | Opus | 9 | One artifact page |
| Feedback hub, one per prototype per review day | Opus | 10 | Each recording's breakdown, Byron's answers, process lessons, the handoff to re-record |
| Fix session, one per feedback round | Opus | 10 | That round's fixes on the prototype's branch, after-shots, the PR body |

Blind eval attempts run on Sonnet; Codex reviews, councils and writes server code and tests, never UI. Briefs for each thread are in [references/session-briefs.md](references/session-briefs.md). Pass the model explicitly on every spawn; for anything not in this table, follow the workspace's model-routing policy if it has one. A single prototype still gets separate design and build sessions; the orchestrator can be the thread Byron started. The mockup builder is a subagent, not a session, so Byron answers one design session for the whole of Phases 1 to 4.

## Phases at a glance

| # | Phase | Byron's part | Main skills | Exit when |
| --- | --- | --- | --- | --- |
| 0 | Frame | Names the scope and how complete | `orchestrate-work` | Tasks exist, scope and completeness recorded, design sessions started |
| 1 | Questions | Voice-over answers | `software-design-sleuth` | Intent brief written from his answers |
| 2 | Mockups, breadth | Voice-over read | `ui-mockups` | 3 to 5 directions screenshotted, his read recorded |
| 3 | Mockups, depth | Voice-over read, "go scope it" | `ui-mockups` | Blends built, flow diagram if interactive, he says scope it |
| 4 | Shape and plan | Approves the shape | `software-design-sleuth`, `consider-contrast` | Shape, plan with milestones, fixture needs, evals, his approval |
| 5 | Fixture and base | None | `gh-stack` if a stack is involved | The fixture is in the repository, reproducible, with gold answers |
| 6 | Build loop, per milestone | None | `byron-ui-taste`, `pr-description` | Every milestone built, evaled, reviewed, proven, recorded |
| 7 | 10x, 100x, draft PR | None | `10x`, `100x`, `codex-review` | Evals re-run, final review, draft PR open, CI green |
| 8 | Second pass, when the completeness asks for it | None | `break-it` | A round finds nothing worth fixing, or three rounds |
| 9 | Explainer and review handoff | Reads it | `byron-artifact`, `draftably` | Published, read back from its URL, server settled, summary written |
| 10 | Feedback round | Records a walk-through | `context-recorder-breakdown` | Every item fixed, decided, routed or logged |
| 11 | Make it real, on Byron's word | Says which prototypes go further | `byronize-task-list`, `gh-stack` | Split plan, PR stack and issue drafts ready for his approval |

## Phase 0: Frame

Entry: Byron names one or more features, usually from a pitch or seed document.

1. **Scope and completeness.** Record in the coordinating task, from Byron's words, (a) the scope: the whole feature by default, or the thin vertical slice he names, and (b) how complete he wants it: build only, build plus second pass, or a usage budget if he gives one. Don't ask if he didn't say; default to the whole feature, unattended, with the second pass only when he asked for "as good as possible" or gave a budget. After this the run doesn't stop for him until Phase 4's approval, then not until Phase 9. A usage budget is a ceiling, never a target: a prototype is done when it matches its shape, plan and mockups with a good experience and polish, however much budget is left. Never spend leftover time or tokens for their own sake. When a pitch is as large as a whole new surface, suggest once a core slice that reaches something testable sooner, with the rest as a follow-up; Byron often answers "do it all", and that's fine.
2. **Tasks.** Create a coordinating task and one task per prototype with the workspace's task script, or a `docs/prototypes/<name>/` folder per prototype where there's no task system.
3. **The app's facts.** From the overlay, or written into the coordinating task now: the repository and its agent instructions, how to start a server and on which port, whether two servers can share its data, the design rules and tokens, the test command, the PR-description skill. Follow the repository's rule on branches; if it says not to create one unasked, ask once, here, whether the prototype gets its own branch.
4. **Start one design session per prototype** with the brief in [references/session-briefs.md](references/session-briefs.md), and a shared notes folder for the group.

Exit: tasks exist, scope and completeness are recorded, design sessions are running.

## Phase 1: Questions

1. Read the pitch, the related code and earlier work with `software-design-sleuth` (intent recovery). Use read-only Sonnet or Codex surveys for wide code reading.
2. **First message to Byron: a plain written numbered list of 8 to 15 questions**, never a multiple-choice question tool. Cover who uses it first and why, where they get into it, what the first slice must answer, the agent's role and what it must never do (if there's an agent), cost and freshness, what's out of scope, hard constraints, what data the feature needs to be worth looking at, and, last, whether the mockups are built live in the app's painter (`ui-mockups` step 3, item 6).
3. He answers by voice-over, often in one long paste. Record it as `intent/intent-brief.md` in the task, his words kept where they decide something, plus a short Intent section in the task file.
4. When his answer asks for a comparison, run `consider-contrast` inline and record the pick.

Exit: the intent brief is written.

## Phase 2: Mockups, breadth

Follow the `ui-mockups` skill, steps 1 to 6: a scratch checkout on its own port (check sibling design sessions' ports and data first), 3 to 5 fundamentally different directions built inside the running app with its real tokens, components and data as throwaway edits that are never committed, labels unique across rounds, screenshots at every width into `<task>/mockups/`, and a Mockups, round 1 section in the task. Ask Byron which directions to push. Every live mock server carries that skill's mock switcher: the quiet icon in the bottom left corner that lists each mock with a summary.

Exit: Byron's read is recorded: kept, dropped, blended.

## Phase 3: Mockups, depth

Follow the `ui-mockups` skill, step 7: 5 to 10 blends with the hard cases, a flow diagram when the feature is a flow, and his read recorded. Keep its **praised list** in the task; Phase 4 carries it into the shape and the summary. Usually he says "go scope it" after round two; a third round only if he asks.

Exit: Byron says to scope it.

## Phase 4: Shape and plan

1. Shape with `software-design-sleuth`: `shape-brief.md` (what's in the scope from Phase 0, what's deferred and why, the praised list), the data path (what the server must add, what can't change), and `implementation-plan.md` in milestones, each with focused tests and a proof. Every prototype gets a written milestone plan, however small it looks. Run two read-only code surveys first (a Sonnet search agent and Codex read-only) and synthesize.
2. **Make the prototype its own dedicated thing** where that keeps it unconflicted with existing features, duplicating existing behaviour when useful; fold it back into shared primitives only after it works.
3. **Fixture needs.** Ask what starting data the prototype needs to really shine: what a user would need to see for the feature to be worth having, what the eval tasks need to have an answer, and the hard cases from the mockups. Check whether an existing fixture has it. Write the answer into the shape: reuse fixture X, extend it with Y, or build a new one.
4. **Evals** from [references/eval-method.md](references/eval-method.md): `evals.md` with 12 to 15 jobs-to-be-done tasks, two or three discriminating ones (some only the new visual can answer, when a visual is the point), the speed walk, the visual read, prompt and change-request suites when there's an agent, and an eval step in every milestone that adds an agent job or a new way of looking at data.
5. **Decide shared questions once.** When several prototypes in a run face the same question (where chat about an object goes, how its history shows), settle it once at the coordinating task and apply it to every prototype, rather than asking per prototype.
6. **Mockup coverage.** Run the `ui-mockups` coverage pass (step 8) against the shape: every UI piece it calls for, and the mockup that shows it. Mock each gap now, or name it in the approval.
7. **Approval, on its own.** Ask for his approval of the shape and plan as its own step, never folded into a go-ahead for the run. Lead with **where the build stops**: what will be built; every statement from his intent answers that the shape narrows, defers or reverses, quoted beside the new reading; every praised mockup that won't be built; and every shaped UI piece with no mockup. The shape may not reverse something he stated without this. Expect him to send it back for more mockups; that's the point.

Exit: Byron approves the shape, with where the build stops in front of him.

## Phase 5: Fixture and base

Entry: the approved shapes say what fixture each prototype needs.

1. **Fixture.** Reuse the existing fixture when it exercises the tasks; otherwise a fixture session builds or extends it. Either way it lives **in the repository** as code and a seed command, so anyone can pull the branch and reproduce the prototype without Byron's own files, databases or accounts. Seed it so the evals have something to find and the feature has something worth showing, prove it loads, and screenshot it in its task.
2. **One copy of the fixture's data per prototype.** Seed or deploy the fixture into its own data store (database, schema or store directory) for each prototype, and give each its own server and port. Never let prototypes share one store: each one's saved objects and new record types leak into the others, so a review on one branch can leave a sibling unable to load, eval leftovers hand later runs the answer, and every server has to queue behind a lock. Use a fresh seed or deploy, not a copy of another prototype's store, and note in the task which store is whose. Reset an eval store before each blind batch by reseeding it when that's cheap.
3. **Base branch, only when prototypes must assume pending work lands.** Merge the pending branches into a shared base, resolve and record conflicts, prove it, and branch the fixture from it. Never include one-offs that won't land. Refresh by merge only and relay new heads to every build session; no rebases, no force-pushes.
4. **Gold first.** Each prototype computes gold answers for its eval tasks from the fixture with a hand-written query, stored with the query in `<task>/evals/gold.md`, before any eval runs. Where the fixture has nothing to find, change the fixture through the fixture session, not from a prototype branch.
5. **Eval driver.** Check the blind browser driver works against the app (see [references/eval-method.md](references/eval-method.md#the-blind-attempt)); extend it if a prototype needs something it lacks.

Exit: the fixture is committed, loads from a clean checkout into each prototype's own store, and gold is written.

## Phase 6: Build loop

Entry: an approved plan, the fixture, gold. The run orchestrator writes the run brief from [references/run-brief.md](references/run-brief.md) into the coordinating task, then starts one Opus build session per milestone per prototype on it and arms a heartbeat.

Each milestone: read, council when the design is open (an Opus subagent and Codex on the same brief), build (Claude writes all UI; Codex writes server code and tests, never UI), focused tests, evals, Codex review sorted into regression / pre-existing / theoretical / wrong, browser proof on the fixture, record. The full loop, the server rules and the usage-limit rules are in the run brief. Run unattended: decide open choices with a council and record them under Decisions made unattended.

**Reuse the app's shells.** The build brief lists the app's existing panel chrome, chat composer, hover card, markdown renderer, query view, table and chart components and error styling. The prototype uses them rather than rebuilding its own, and each review checks that none was rebuilt.

**Build to the mockups.** The picked mockup is the most important design artifact; follow the `ui-mockups` skill, step 9. The built screen looks very close to it, pixel for pixel, or the task records a real reason for each difference; the built markup needn't match the mockup's HTML. A council chooses among mocked designs and never invents a new visual. UI the mockups don't cover is mocked first, built as drawn, and listed as not from an approved mockup at the top of the summary.

**On by default.** The feature is on with no flag, env var or URL parameter: the branch, started with the plain command at the normal URL, shows it. A setting the code needs later defaults to on.

Exit: every milestone is complete in the task, with evidence linked.

## Phase 7: 10x, 100x and the draft PR

1. Run `10x` on the prototype's UI, then the `100x` craft pass.
2. Re-run the discriminating tasks, the speed walk and the visual read; record the round.
3. Final Codex review of the whole branch; fix regressions.
4. Open one draft PR per prototype (into the fixture or base branch when there is one) with the `pr-description` skill: what it is and isn't, how to try it from a clean checkout (branch, seed, plain start command, what to click), screenshots attached with `gh pr create --attach`, eval results against targets before and after each round, the review outcome, decisions made unattended, the praised mockups not built, and how it would be split. Never mark it ready, merge it, or request reviewers.

Exit: the draft PR is open and CI is green (fix a red check's cause; never skip it).

## Phase 8: Second pass

Runs when Phase 0's completeness asks for it, and only for real gaps against the shape, the mockups or the experience; never to use up budget. Each round: three independent reads (`break-it` with live probes, an Opus subagent critiquing fresh screenshots with `byron-ui-taste` and no code, Codex reviewing the whole diff from scratch at high effort), the full eval sweep with two new personas, a council on the top three problems, fixes, re-runs, and a PR description update. Stop when a round finds nothing worth fixing, after three rounds, or when the budget runs out.

## Phase 9: Explainer and review handoff

Entry: every prototype's Run state is done.

1. **Explainer.** One Opus subagent per prototype builds a page with `byron-artifact` by [references/explainer.md](references/explainer.md): For the user first, mockup versus built marked on every image, planned versus built, and what's deliberately missing. Read each published URL back after every publish.
2. **A settled server.** Before Byron reviews, leave the app reproducible and quiet: warm the server, run any automatic agent work ahead of time or turn it off so nothing changes under him while he reads, and say in the handoff which background behaviours are on.
3. **Summary.** The orchestrator writes one table row per prototype (draft PR, head, what to look at first, explainer link), what the evals found and changed against their targets, every praised mockup deferred, every screen built without an approved mockup, and known limits. Then a short retro of the page process.

Exit: Byron has the summary and the links.

## Phase 10: Feedback round

Entry: Byron records a walk-through (with Context Recorder), usually following the explainer's For the user steps.

One feedback hub session takes every recording of the day for a prototype: the breakdown, Byron's answers and the handoff. Each fix round runs in a fresh fix session whose brief names that round's feedback document as the source of truth and repeats his decisions (see [references/session-briefs.md](references/session-briefs.md)). The hub stays small enough to take the next recording; the fix session starts clean.

1. Run `context-recorder-breakdown` on the recording: an exhaustive categorized feedback list at `<task>/feedback/<date>-recording.md`, with its check proving every comment and mark was covered.
2. Sort every item:
   - **Prototype fix:** back through Phase 6's loop on the same branch and PR, then a PR description update. When an agent-driven feature fails in several different-looking ways (a validation error, a wrong but valid result, a silent "nothing changed"), look for one shared cause in what the agent can express before patching each symptom.
   - **Decision for Byron:** a decision step in the prototype's task with the options. When the decision is whether to keep a surface, the options are keep it, change it or drop it; hiding it behind a flag is never one of them.
   - **General UI feedback** about the host app, not the prototype: one shared task for the app, not the prototype's steps.
   - **Process lesson:** anything that says the process produced the wrong thing or made him repeat himself. Append it to the overlay's feedback log (or the coordinating task's, with no overlay). When the lesson holds for any app, fold it into this skill too and mark it folded.
3. **Fix round.** Before any fix, show Byron the decision items in one list with a recommended option each and wait; when he says not to ask, take the recommendations, say which, and go. Fix in place: keep the existing UI elements and don't replace or redesign controls the feedback didn't mention. **A new surface gets a quick mockup first.** When a settled decision needs a surface no mockup shows (a new view, mode or panel), make one best-guess mockup of it by the `ui-mockups` skill's quick mockup, show it to Byron, and build it only after his read; carry on with the other items meanwhile. A recommendation written from a passing phrase can be wildly off, and one mockup shows that in minutes. When several agents fix in parallel, give each its own server and its own copy of the fixture's data (Phase 5), or batch server edits and restart once, and do browser checks only after the server-side agents finish: a hot-reloading save restarts the server under everyone. Save one screenshot per fixed item into the feedback folder as it's verified (state, round, commit).
4. **Siblings.** When prototypes are reviewed one after another, turn each review's complaints into a checklist and fix the matches in the prototypes not yet reviewed, before their reviews.
5. **Prove the round with a walk before handing it back.** Once the fix session is reasonably confident it has fixed most of what Byron raised, it walks the app in a browser on the pushed head: his recorded path when it still applies, or a similar walk that exercises what changed and shows each of his problems resolved, because a round often changes the user journey enough that his old path no longer fits. Report what the walk showed, then offer a short second recording; it confirms the fixes and surfaces the next gaps. Republish the explainer only when Byron asks.
6. Record a dated update in each prototype task and the coordinating task. When Byron's answers say what a surface is for, or change what he wants it to be (not just how it looks), add that to the task's Intent section as a dated line in his words, so the next round's recommendations start from it.

Exit: every item is fixed, decided, routed or logged, and the short re-recording is done or offered.

## Phase 11: Make it real

Entry: Byron says which prototypes go further, after their feedback has landed. Until then a prototype stays one draft PR.

1. Plan the split with `byronize-task-list`: thin vertical slices, each a reviewable PR with its own tests and proof, in dependency order. Fold the prototype's dedicated objects back into shared primitives where Phase 4 said they belong.
2. Build the stack with `gh-stack`, cutting from the main branch rather than the fixture branch; the fixture goes in as its own PR first if it isn't there yet.
3. Draft an epic and one issue per slice in the team's tracker format, as drafts in the prototype's task. File nothing until Byron approves each.
4. Carry the evals: the scripted browser specs and suites move with the slices that need them.

Exit: the split plan, the stack's first PRs and the issue drafts are ready for his review.

## Things Byron should never have to say

- Questions are a plain written list, not a question tool.
- Mockups are real HTML in the running app with real tokens; directions vary, theme doesn't.
- Mockup labels are unique across rounds.
- An interactive flow gets a diagram of how its views connect.
- The fixture is what makes a prototype shine; decide it in the shape, keep it in the repository, reproducible by anyone.
- Evals are woven into every milestone, including how long the user sits waiting.
- Councils include Codex; Codex never writes UI code.
- One branch and one draft PR per prototype; split later.
- No messages to anyone, no tracker writes and no review requests during the run. A draft prototype PR gets no reviewers.
- Expect five-hour usage limits: keep Run state current and resume with a heartbeat.
- The feature is on by default: no flag, env var or URL parameter.
- Mockups he praised are built or explicitly deferred at the top of the summary.
- A surface no mockup shows gets one quick mockup before it is built, in a feedback round too.
- An ask in a review ("I want…", "what's missing is…") becomes a fix or a decision, never a quiet future idea.
- Targets are tried hard and reported; a missed target never throws the prototype out.
- Explainer pages mark mockup versus built, show planned versus built and what's missing, include the user's side, and are checked at their published URL.

## Where everything lands

`<task>` is the prototype's task folder (`tasks/TASK-NNNN/` in a planning workspace).

| Artifact | Path |
| --- | --- |
| Intent, shape, plan | `<task>/intent/` |
| Mockup screenshots | `<task>/mockups/r<round>-<letter>-<name>.png` |
| Flow and shape diagrams | `<task>/diagrams/<n>-<name>.draft`, embedded in the task |
| Eval list, gold, round reports | `<task>/evals.md`, `evals/gold.md`, `evals/round-N/report.md`, `evals/second-pass/round-N/report.md` |
| Codex reviews and council reports | `<task>/reviews/` |
| Break-it report | `<task>/break-it/` |
| Milestone and proof screenshots | `<task>/screenshots/` |
| Decisions made unattended, Run state | Sections of the task file |
| Run brief, scope and completeness, run log, summary, page retro | The coordinating task |
| Recorder feedback | `<task>/feedback/` |
| Split plan and issue drafts | `<task>/real/` |
| Code and fixture | The prototype's branch in the app's repository only; never planning files |
| Throwaway output (council scratch, eval run dirs) | A Git-ignored `tmp/` or the session scratchpad |

Link every asset from its task, and commit planning files as each step lands.

## References

- [references/session-briefs.md](references/session-briefs.md): briefs for every kind of session.
- [references/run-brief.md](references/run-brief.md): the rules every build session follows.
- [references/eval-method.md](references/eval-method.md): the four eval legs, targets, the blind driver, rounds and the council.
- [references/explainer.md](references/explainer.md): the explainer page, the review handoff, and the browser traps.
