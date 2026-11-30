# Run brief template

The run orchestrator copies this into the coordinating task as `prototype-run-brief.md`, fills in the bracketed values from the local overlay (or the facts Phase 0 recorded), and points every build session at it.

## Contents to write

### Who, why, and what's approved

One paragraph: the prototypes, their tasks and the coordinating task; Byron's goal in his words; the scope and completeness from Phase 0; which plans his approval covers. On an unattended run: nothing waits on him, don't ask him anything.

### What you may and may not do

- Decide open choices yourself (council first when it's a real design question) and record each under Decisions made unattended in your task: the choice, the alternatives, why.
- No communication with anyone: no tracker writes, no chat messages, no email, no PR comments addressed to people, no review requests, no `@` mentions.
- One branch and one draft PR per prototype, into `[fixture or base branch]`, so the diff shows only the prototype and no code owner is asked. Never mark it ready, merge, push to the main, base or fixture branch, or force-push.
- Never rebase. When the orchestrator says the fixture moved, `git merge origin/[fixture branch]`.
- **The feature is on by default.** No flag, env var or URL parameter: the branch started with the plain command shows it at the normal URL. A setting the code needs later defaults to on.

### Setting up

1. Read the repository's agent instructions and list its skills; follow them where a step matches.
2. Make your checkout from the fixture branch the way the repository does (its worktree tool, or a plain `git worktree add`); check `git log --oneline origin/[fixture branch]..HEAD` is empty.
3. Push early and after every milestone.

| Prototype | Task | Branch | Port |
| --- | --- | --- | --- |
| `[name]` | `[task]` | `[branch]` | `[port]` |

### The loop for each milestone

1. **Read** the milestone and its eval steps.
2. **Council when the design is open:** an Opus subagent and Codex (`codex exec` read-only at high effort, or the `codex-review` skill's runner) get the same brief with the code, not your conclusion. Synthesize, decide, record. Don't council what the plan or mockups already settle.
3. **Build.** All client and UI code is Claude's; load `byron-ui-taste` in full first and follow the repository's design rules, its tokens and the task's mockups. Codex writes server code and tests (workspace-write sandbox, "leave changes uncommitted"); review its diff, run the tests, commit it yourself.
4. **Test** with the milestone's focused tests, never whole suites.
5. **Eval** by your `evals.md` and the eval method: gold first, the legs the milestone lists (the speed walk once there's a flow to walk), an improvement round where the plan says so. Reports go to `[task]/evals/round-N/report.md`.
6. **Codex review** of the milestone's diff: correctness, tests, data paths, demo-breakers. Sort each finding into regression, pre-existing, theoretical or wrong; fix regressions; note the rest.
7. **Prove it** with browser screenshots on the fixture, saved to `[task]/screenshots/`, taken with no flag or URL parameter.
8. **Record:** milestone status, a dated update, and a Run state section (where you are, what's next, branch head, server held or not) so a fresh session can resume from the task alone. Commit planning files.

After the last milestone: `10x`, then `100x`, re-run the discriminating tasks and the speed walk, final Codex review of the whole branch, then the draft PR.

### The server

Start it with `[start command]` on your port, with no feature env vars.

Each prototype has its own copy of the fixture's data (Phase 5), so no server waits on another. Only when that truly can't be done, and two servers must share one store, take turns with a lock directory:

- Take it: `mkdir [lock path]` (fails if held), and write your task and the time to `owner.txt` inside. If a server nobody's lock covers is running on that data, stop it.
- Hold it for one proof or eval batch, at most 60 minutes, then stop the server and remove the lock. A lock older than 90 minutes is stale: remove it and say so in your task.
- Never end a turn waiting on the lock with nothing to wake you: run a background watch (`until [ ! -d [lock path] ]; do sleep 30; done` with a deadline) and take it the moment it frees.
- While you wait, build, write tests, run hermetic tests, or plan the next milestone.
- Run evals against a pinned eval checkout (a second checkout of the branch, never pushed) when Codex is editing the build checkout, so a hot reload never lands mid-batch.

### Eval hygiene

- Before every blind batch, clear what earlier blind runs left in the shared fixture (saved items, views, dashboards) that could give the answer away: only items eval runs created after the run started, never the fixture's own. Write each deleted item's title, id and creation time to the round report first. A batch that ran with a giveaway is graded contaminated and re-run.
- Follow the blind-run rules in the eval method: at most three attempts at once per server, the machine's load under its core count, every driver process stopped after a batch.

### Finishing

Draft PR titled `[Wave N] prototype: [name]`, described with the `pr-description` skill: what it is and isn't; how to try it from a clean checkout (branch, seed, plain start command, what to click); screenshots attached with `gh pr create --attach` or `gh pr edit --attach`; eval results against targets before and after each round; the review outcome; decisions made unattended; what's deliberately missing; how it would be split if it becomes real. Then set Run state to done, add a dated update, and end with a short report: PR link, branch head, targets met or missed, praised mockups not built.

### Second pass

Only when the completeness asks for it, and only for real gaps against the shape, mockups or experience. Each round: break-it, a fresh-eyes Opus critique of new screenshots with `byron-ui-taste`, a from-scratch Codex review at high effort; the full eval sweep on a clean fixture with two new personas; a council on the top three problems; fixes; re-runs; a PR description update with new screenshots. Stop when a round finds nothing worth fixing, after three, or when the budget is spent.

### Usage limits

The run spans days and will hit five-hour limits. Keep Run state current after every step so the orchestrator can resume you with "continue", and end your turn when your milestone is recorded: each milestone gets its own session, because a builder that runs every milestone in one session compacts repeatedly and loses detail. On resume, check git status, server status and the lock before redoing a step.

## The orchestrator's side

- **Heartbeat.** A scheduled job in the orchestrator session (twice an hour, at odd minutes) lists the run's sessions; a build session that is idle with Run state not done gets "continue" plus any news, and a finished milestone gets a fresh session for the next one. A failed or vanished session gets a replacement with the same brief and model. It removes stale locks, logs real changes to the run log, and deletes itself when every PR is open and done. Its prompt never calls a tool that needs permission, since nobody is there to approve.
- **Relay.** Fixture and base refreshes go to every build session.
- **Run log.** One dated line per real change in the coordinating task.
- **CI before the summary.** Check every draft PR's CI before writing the summary; send a red check back to its session to fix the cause.
- **Budget.** If prototypes finish early and the completeness allows it, send them into the second pass rather than stopping.
