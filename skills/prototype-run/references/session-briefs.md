# Session briefs

Start-session briefs for each kind of thread in a prototype run. Fill in the brackets from Phase 0 and the local overlay. Every brief also names the shared notes folder, says to read the workspace's and repository's agent instructions first, and passes the model explicitly. Title each session in the workspace's title format.

## Design session (Phases 1 to 4), Opus

> Run the `prototype-run` skill's Phases 1 to 4 for this feature of [app]: **[one-paragraph description in Byron's words]**. Starting point: [pitch or seed document and section]. Scope and completeness: [from Phase 0]. Fixture: [the existing fixture, or "decide what's needed in the shape"].
>
> 1. Keep all notes, intent and screenshots in [task].
> 2. First message to Byron: a plain written numbered list of 8 to 15 intent questions, not a question tool. Cover [the topics that matter for this feature]. He'll answer by voice-over; record it as intent with `software-design-sleuth`.
> 3. Then mockups per Phases 2 and 3 with the `ui-mockups` skill: 3 to 5 directions built inside the running app with real tokens, labelled `R1-A`…, screenshotted into the task, each with a one-line direction and trade-off; then a depth round after his read. Never commit the mockup edits or open a PR from the scratch checkout. [Sibling sessions] run the app on other ports; check before starting yours.
> 4. After he says to scope it: Phase 4's shape brief, data path, fixture needs, implementation plan and `evals.md`, then ask for his approval.
>
> Done when Byron has approved the shape and plan. Don't build beyond the mockups in this session; fresh build sessions implement it.

## Fixture session (Phase 5), Opus

Only when the shapes say the existing fixture isn't enough, or the prototypes must assume pending work lands.

> Build the shared starting point for [the prototypes] in [repository], following the `prototype-run` skill's Phase 5. (1) If needed, a base branch: main plus [the pending branches to assume landed], merged, conflicts recorded in the task, proven with [the repository's checks]. Leave out [work that won't land]. (2) The fixture on its own branch from the base: [the data the shapes asked for] as code with a seed command, seeded so the evals have something to find and the features have something worth showing, proven with screenshots in the task, reproducible by anyone from a clean checkout. (3) Refresh by merge whenever main or a pending branch moves, and report new heads to the run orchestrator; never rebase or force-push.

## Build session (Phases 6 to 8), Opus

> Build milestone [M] of the [feature] prototype for [task] from its approved plan ([path]) on [branch], following [coordinating task]/prototype-run-brief.md in full: the milestone loop, the server rules, eval hygiene, finishing and the second pass. The feature is on by default: no flag, env var or URL parameter. Start from the task's Run state, keep it current after every step, and end your turn once the milestone is recorded; the orchestrator starts a fresh session for the next one and resumes you with "continue" after a usage limit. The last milestone's session is done when the draft PR is open, CI is green, and Run state says done.

## Page builder (Phase 9), Opus subagent

> Build the explainer page for the [feature] prototype ([task], draft [PR link]) with the `byron-artifact` skill, following the `prototype-run` skill's `references/explainer.md`: For the user first, image kinds on every image, Planned vs built checked against the branch, the plain try-it command and what's deliberately missing. Sources: the task and its `evals/`, `screenshots/`, `mockups/` and `diagrams/` folders, and the PR description. Publish, then read the published URL back and report what it shows. Report the URL, what you checked, and what you didn't.

## Feedback session (Phase 10), Opus

> Run the `prototype-run` skill's Phase 10 on Byron's recording at [path]: `context-recorder-breakdown` into an exhaustive feedback list in the prototype's task, then sort each item into a prototype fix (back through the build loop on the same branch and PR), a decision step for Byron, general UI feedback for the host app's shared task, or a process lesson (append to [the overlay's feedback log], and fold into the skill when it holds for any app).
