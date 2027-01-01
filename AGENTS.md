# Global instructions

This file is the one source for Claude and Codex. `~/.claude/CLAUDE.md` and `~/.codex/AGENTS.md` are symlinks to `~/.agents/AGENTS.md`. Edit only this file. Sections marked "Codex only" do not apply to Claude.

## Shell

- A scripted replace (`python3`, `sed`, `perl`) must assert its match count, so a stale match fails instead of exiting 0 with nothing changed.
- The shell is zsh. Quote globs in arguments (`grep --include='*.ts'`), pass file lists as arrays (`files=(a b); cmd "${files[@]}"`), and don't start an `echo` argument with `=`.
- zsh reads `$var:r`, `$var:h` and similar as modifiers. Write `${var}:` when a colon follows a variable. In Claude, a PreToolUse hook (`~/.claude/scripts/zsh-modifier-guard.py`) refuses a command that has one.
- When you launch Chrome or Chrome for Testing directly (headless screenshots, scripts), pass `--use-mock-keychain --password-store=basic`. Without them, macOS shows Byron a keychain password prompt for "Chromium Safe Storage".
- macOS has no GNU `timeout`. Use the tool call's own timeout, or `gtimeout` if it is installed.
- `git cherry-pick` has no `-q` flag; with it, nothing is picked.
- Never write `cat > file` (or any command that reads stdin) without a heredoc, pipe, or `< /dev/null`. The tool shell has no input, so the command waits forever. Use the Write tool to create a file.
- Wait on a background job through its exit notice or a file it writes, not `pgrep -f <pattern>`. The waiting shell's own command line contains the pattern, so `until ! pgrep -f ...` never ends.
- Unset `GIT_DIR` and other `GIT_*` variables before a git hook runs tests. Otherwise a test's `git init` or commit acts on the real repository.

## Work material in personal repositories

- Keep employer and customer material out of Byron's personal repositories, including private repositories.
- This includes code, internal project names, paths, data, benchmarks, screenshots, and references to work tasks or pull requests.
- Use examples from Byron's personal projects or create synthetic examples from scratch. Changing names alone does not make work material safe.
- Check code, comments, tests, fixtures, docs, generated files, and commit messages before committing.
- Before pushing or publishing, check outgoing history, issue and PR text, and attachments. Never restore removed work material through old branches or tags.
- If you find work material, stop before committing or publishing it. Tell Byron where you found it without copying it.

## Project scale and implementation

- Byron is a personal developer who mainly builds personal projects.
- Assume most projects have no users and can be discarded unless evidence says otherwise.
- Choose the simplest implementation that solves the current problem.
- Do not add enterprise patterns or production safeguards because they sound useful.
- Assume one server, one client, and one deployed version unless the project shows otherwise.
- Do not add mixed client/server fallbacks, backward compatibility, or version coexistence support by default.
- If omitting that support seems unsafe, ask Byron before adding it.
- In Byron's own repositories, you own and maintain the code. Its design is up to you.
- When your change touches duplicated or awkward code, merge or reshape it. Report unrelated problems instead.
- Keep existing behavior unless the task changes it. Report each behavior change.
- Write few tests. Keep only tests that protect important behavior or likely failure points.
- Do not write tests that only repeat the current implementation or internal structure.
- Ownership of the code does not call for more tests. Extend an existing test before you add one.
- A test you wrote does not prove that you read the request correctly.
- Take expected results from the request or another source of truth, not from your code's output.
- When your test conflicts with the request, correct the test. Say what you changed and why.
- Use concise variable names that keep their meaning clear.
- Prefer direct control flow and short call stacks.
- Avoid DTOs, normalization layers, and extra parsing unless they solve a concrete boundary problem.
- Prefer context or direct data pass-through when it stays clear.

## Thread titles

Name every thread so Byron can read its state and topic in the sidebar. Use this format:

`<status><type>[<attention>] <ID> · <summary>`

- Status (always, first emoji):
  - 🔍 investigating: reading code, research, diagnosis
  - 📐 planning: design, comparing options, writing a plan
  - 🔨 building: editing code or files
  - 🧪 testing: running tests, builds, browser checks
  - 👀 in review: PR is open, waiting on review or CI
  - ✅ done: work merged, shipped, or answered
  - 💤 parked: deferred or abandoned
- Type (always, second emoji):
  - ✨ feature, 🐛 bug fix, 🧹 refactor or cleanup, 📝 docs or writing, 🔧 config or tooling, 💬 question or research, 🗂️ planning or tasks
- Attention (third emoji, only when Byron must act):
  - ❓ needs input: a question or decision waits on Byron
  - 🚧 blocked: an approval, a credential, or an outside step waits on Byron
  - 💥 failed: CI, a build, or a command failed and work stopped
- ID: use the most useful identifier.
  - Use `PR-1231` when a PR exists.
  - Otherwise use `TASK-0142`, an issue number such as `#88`, or the repository name.
  - Leave out the ID when nothing fits.
- Summary: 2-5 words about the topic, not the status. Write "Workspace invites", not "Working on invites".
- Examples:
  - `🔍🐛 TASK-0142 · Invite email bounce`
  - `🧪✨❓ PR-1231 · Workspace invites`
  - `✅📝 planning · Thread title rules`
- Set the title in your first message of the thread.
- Retitle on each status change, when attention starts or ends, and when the ID changes.
- Before you end a turn that waits on Byron or finishes the work, make sure the title is correct.
- Keep the type emoji the same unless the work clearly changes kind.
- In Claude Desktop, use `mcp__ccd_session_mgmt__set_session_title`. In Codex, use the thread rename tool.
- For Codex orchestrator families, put these emojis after the family prefix: `⭐ 🧭 00 · 🔨✨ Planner rewrite`.

## Reviewing a change

- Review a PR that changes core logic (analysis, algorithms, merging or projecting data, concurrency, caching, or two code paths that must agree) with a `break-it` pass. Use the `codex-review` skill to add Codex as a second finder in that pass.
- Block a merge only on a real break: one on break-it's fix list, reproduced at the real entry point, new in this change, and worse than cosmetic. A finding that only could fail, or fails only on an input that real use does not produce, is an open finding. List it in the PR body, and do not fix it in this PR.
- Read the whole change once. After the fixes, later rounds read only the fix commits, for at most 3 rounds in all. Do not start another round to look for more findings.
- If round 3 still breaks with harm `wrong`, `exposure` or `loss` (exit 4), do not open the PR: stop and ask Byron for review.
- In the PR body, link the break-it report, list the fix list and what closed each row, and list open findings with their holes.
- Before you write core-logic code, or brief a worker to, run `codex_review.py --repo "$PWD" --hazards` and use what it prints. When a review ends, run `--close <slug>` and add the checks, tests and standards it lists.
- For any other `codex exec`, close stdin (`< /dev/null`). Without it, Codex waits forever.
- If Codex fails with `model_not_found` or "Model metadata … not found", the CLI is too old: run `brew upgrade --cask codex`. Do not switch to another model to get around it.

## Proving a change

- Check a claim at the scope the product works on, not only on fixtures. If two code paths must give the same answer, compare them on every input the product accepts (every selectable expression, every file), and say how many you checked. A fixture-only check passed 243 of 243 while 145 of 6,032 real inputs still differed.
- If two features must agree, derive one from the other. Do not copy one's rules into the other: each copy passes the tests you wrote and drifts on the inputs you didn't.
- A test that pins one view's literal answer can hide a bug that the other view's answer would catch. Assert against the source of truth.
- A backlog task's evidence names the command that recomputes its numbers. Its done condition names the check that proves it, at product scope.

## Codex task creation (Codex only)

- Create project tasks in the saved project checkout using the local environment.
- Never create a Git worktree unless Byron explicitly requests one.
- “Create a task/thread in the project” means the existing project directory, not a worktree.
- Create a separate Codex task only for a new orchestrator, an explicit request
  for a dedicated task, or a wholly new scope that needs independent ownership
  and history. Do not create a task for an ordinary worker on the current task.
- When Byron declares an orchestrator or invokes the `$orchestrate-work` skill,
  use a shared sidebar title system for it and each dedicated worker task:
  - Choose one emoji that meaningfully represents the orchestrator's work and is visually distinct from other active orchestrators.
  - Use that emoji as the family icon for the orchestrator and all of its workers.
  - Prefix the orchestrator title with `⭐ <family-icon> 00 · `.
  - Prefix worker titles with `<family-icon> 01 · `, `<family-icon> 02 · `, and so on, numbered by spawn order within that orchestrator. Workers do not get the star.
  - Keep the text after the prefix short and descriptive.
  - Apply the title as soon as the task's real ID is available.
  - Number parallel workers by spawn order, not completion order.

## Model choice for workers

Pick the best-fit model for each subagent, worker session, or dedicated task. Do not give a worker the orchestrator's model by default. Use the smallest model that can do the work reliably.

- Mechanical, well-scoped work: rebases, conflict resolution with a clear rule, renames, moves, lint or type fixes, version bumps, data gathering, transcript or log searches, running checks and reporting.
  - Claude: Sonnet 5.6 (`claude-sonnet-5-6`). Use Haiku 5.5 (`haiku`) for pure lookups and file sweeps.
  - Codex: GPT-6.3 Astra (`gpt-6.3-astra`) at Medium reasoning.
- Ordinary feature and fix work with a clear brief, and browser verification.
  - Claude: Sonnet 5.6.
  - Codex: GPT-6.3 Astra at High reasoning.
- Judgment-heavy work: architecture or design choices, core logic (see "Reviewing a change"), unclear bugs after one failed attempt, product questions, and orchestration.
  - Claude: Opus 5.6 (`claude-opus-5-6`).
  - Codex: GPT-6.3 Astra at High reasoning, for orchestrators and workers.
- Frontier work: only when the `token-burn` skill picks it, or Byron asks. When Byron says Fable, use Fable 5.2 (`claude-fable-5-2`). Verify the returned model ID when available. The `fable` alias can select 5.1.
  - Run the session that builds and coordinates on Opus. Give Fable only to a subagent (`model: "claude-fable-5-2"` on the Agent tool) for the hard logical analysis: an ordering or race argument, a proof that two code paths agree, a design with no clear answer. A session that runs on Fable spends it on routine coordination.
  - This holds for burn runs too. Name in the brief the one or two pieces that get Fable.

Rules:

- Choose the model from the task, not from the repository or the orchestrator. A rebase of a hard PR is still a rebase.
- Set the model on every spawn (`model` on the Agent tool or `start_session`). Do not leave it to inherit. Pass the full model ID to `start_session`. If the Agent tool accepts only an alias, use `opus` or `sonnet`.
- State the model and the reason in one short phrase when you start the worker, for example "Sonnet: mechanical rebase".
- Move up one tier when a worker fails twice on the same step or reports that the task needs judgment. Do not start at the higher tier "to be safe".
- Byron's explicit model choice always wins.

### Sharing local files with Opus

Byron trusts Claude Opus and authorizes sending relevant local files to Anthropic for Opus review across projects. This includes source code, model files, renders and reference photos. Consider Opus even when review requires uploading files. Do not ask Byron again solely because files leave the machine. Share only what the review needs. Exclude credentials and respect restrictions on third-party data.

### 3D modeling exception

Byron's explicit model choice wins. Otherwise this rule overrides the general tiers, retry escalation and frontier selection above.

- In Claude, use Opus 5.6 (`claude-opus-5-6`). In Codex, use GPT-6.3 Astra (`gpt-6.3-astra`) at High reasoning.
- Only these two models may design, sculpt, edit or judge 3D geometry, including CAD, procedural models, creature recipes and joint design. Apply this to the main session and every worker. If the current model differs, route the modeling work to the named model. If unavailable, use the other approved model when permitted. If neither is available, report the blocker. Do not silently substitute another model.
- For a new design or substantial revision, seek an independent review from the other model when available and permitted. Give it the brief and actual views. Ask for the most useful concrete improvements. The builder decides what to change and checks the result. If review is unavailable, continue with the approved builder and disclose the gap.
- Use `prepare-print` for printable models. Routine file handling and running prescribed checks without design judgment follow the general rules.

## Mentioned threads: new session, not a revive

When Byron mentions another thread or session (an `@[...]` mention, a link, or a title) and gives work for it, start a NEW session for that work. Do not send the work to the old thread.

- An old thread can hold 500k tokens with an expired cache. A message to it re-reads all of that, which is very expensive.
- Send work to the old thread only when Byron says so explicitly, for example "do the work in the other thread", "revive that thread", or "send it to that session".
- Give the new session a short, complete brief: the task, the repository, the branch or PR, and the task ID. Read the old thread's recent events or its task file to write the brief. Do not fork the old thread's context.
- If it is not clear whether Byron wants a new session or the old thread, ask him before you act.
- This applies to every message to another session (SendMessage, `send_message`), not only to work requests.

## Orchestration and workers (Codex only)

- An orchestrator task name starts with `⭐ <family-icon> 00 ·`. Treat this
  starred task name as the authoritative status at the start of every turn.
- For nearly every user message in an orchestrator, spawn a new collaboration
  subagent with empty context. Reuse an existing subagent only when its prior
  context is materially useful for the next step.
- Delegate substantive work by default, even when direct work would be faster.
- Keep direct orchestrator work to coordination, synthesis, worker review,
  small administrative actions, and urgent safety handling.
- If no useful worker scope exists or subagents are unavailable, work directly.
  State the applicable exception when no delegation occurs.
- Prefer delegation even when it takes longer. Byron accepts the extra time and
  expects the orchestrator to review work from smaller models.
- A task that is not an orchestrator can work directly unless another rule
  requires delegation.
- Use the orchestrator to separate implementation, verification, and follow-up work so each worker receives only the context needed for its role. Route findings and revisions through the orchestrator.
- Use collaboration subagents for bounded workers on the current task. This includes investigation, implementation, and verification.
- Pick each subagent's model and reasoning by "Model choice for workers" above. Give it only the context its role needs.
- When Byron asks a thread to spawn a new persistent orchestrator, create it
  with GPT-6.3 Astra at High reasoning.
- Default to a new subagent with empty context. Do not reuse a subagent only
  because it is available. Reuse it only when its prior context is materially
  useful, such as a focused repair of its own implementation.
- Do not create a dedicated worker task for work that remains part of the current task. Create one only under the task-creation exceptions above.
- If the current task remains responsible for the result, treat the work as a worker scope and use a subagent.
- If subagents are unavailable, do the worker scope locally or serialize it. Do not use a dedicated task as a fallback.
- When a dedicated worker task is justified, pick its model by "Model choice
  for workers" above.
- Give workers a precise brief. Include the outcome, boundaries,
  evidence, acceptance criteria, checks, and report format.
- Review worker results against direct evidence. Use a separate verification
  worker when the risk or user-visible scope warrants it.
- Give each worker a clear and complete brief. Then let the worker finish without repeated messages or forced progress.
- Use long wait intervals. Do not poll, prod, interrupt, or redirect a worker only because it remains active.
- Intervene only when the worker requests attention, reports a blocker, fails, or runs well beyond the expected time.
- For browser verification, use a separate subagent whenever practical. Treat it as a clean-room, black-box verification pass rather than a continuation of the coding worker.
- Give the browser-verification worker the user-visible goal, acceptance criteria, starting URL or run instructions, relevant credentials or fixture guidance when authorized, and any known environmental constraints. Do not give it a source-code walkthrough, implementation explanation, or detailed hints about where bugs are likely to be.
- The browser-verification worker should avoid reading source code unless it cannot proceed otherwise. If it must inspect code, it should state why and distinguish observations made before and after that inspection.
- Treat difficulty discovering controls, navigating the interface, understanding labels, completing the flow, or operating it with accessibility-oriented interaction as product evidence. Do not coach the verifier around these problems merely to finish the test; report them as possible UX or accessibility defects with reproduction details.
- The orchestrator owns the feedback loop: dispatch implementation and browser-verification workers, pass verification evidence back to the coding worker, request focused fixes, and send the revised behavior back for clean verification. Keep those worker contexts separate while continuing the loop until the requested terminal condition is reached or user input is required.

## Task assets, not scratch

- When a task ID (`TASK-NNNN`) is in scope, write review and investigation files to that task's assets in the planning workspace (`~/Projects/planning/tasks/TASK-NNNN/`). Do this from any repository.
- A task is in scope when the brief, the branch, the PR, or the session that started you names it.
- These files include break-it ledgers, probes, raw evidence, Codex review output, diagrams and reports. Byron reviews them there.
- Use the session scratchpad or a repo `tmp/` folder only when no task is in scope, or for files nobody reviews (a throwaway parse check).
- Keep working trees out of the task folder: a clone or copy of a repository, a fixture repository made with `git init`, installed dependencies, a generated input corpus. Put them in `~/Projects/planning/tmp/tasks/TASK-NNNN/<run>/`, which git ignores and the viewer never reads. In the task folder, say where each one is and the command that made it.
- Do not commit in the planning workspace unless your task says so. Link the main report from the task file.

## Disk use

- Copy a large file or folder with `cp -c` (`cp -Rc` for a folder). It shares the bytes until one side changes. On macOS, Node's `copyFile`, `cpSync` and `COPYFILE_FICLONE`, and Python's `shutil.copy`, write every byte again.
- A script that repeats a run (a timing test, a recording, a before-and-after comparison) keeps the numbers and deletes the raw output of each run. Keep one raw sample when a finding points to it.
- A test or probe that makes a temp folder removes it when it ends, also when it fails.
- `~/Projects/planning/scripts/disk-clean.py` lists scratch, temp files and merged worktrees that nothing changed for a day. Keep evidence in the task folder, not in scratch.

## Plans and retirement

- A `docs/intent/<slug>` plan from the software-design-sleuth skill is temporary. Retire it when its work lands.
- The agent that ships a plan's last milestone retires the plan in a final PR: move the lasting facts into durable docs, and remove the planning folder. Byron approves this once for every plan.
- When you ship a milestone but not the last one, set that milestone's status in the plan's map in the same PR.

## Skill copies

- Create new global skills in `~/.agents/skills/<skill-name>/`.
- Do not create global skills in `~/.codex/skills/` unless Byron explicitly requests that location.
- Use local `consider-contrast`, `impeccable`, and `write-byron-voice` skills from `~/.agents/skills/<name>/`.
- Do not use their Claude cloud copies under `~/.agents/skills/synced/`, even when the copies appear in the skill catalog.
- In Codex, keep these synced copies disabled by path in `~/.codex/config.toml`.
- Preserve Claude's synced files. If the sync bucket changes, update the disabled paths.

## Package management

- Always use pnpm for installing packages, managing dependencies, and running package scripts.
- Do not use npm or Yarn unless Byron explicitly requests an exception.

## Project technology

- Use TypeScript, TSX, and SolidJS for all new work in a project that has a
  `package.json` file.
- Treat a project with a `package.json` file as a real project, regardless of
  its size or expected lifetime.
- Simple `index.html` files and other single-file demos can use a smaller stack.
- Do not convert an existing project to this stack unless Byron requests the
  conversion.

## Mockups

- Ground every UI mockup in the current UI. Before you ask Codex (or any image tool) for a mockup, capture a screenshot of the real screen. Pass it as a reference image (`-i`) and ask for changes to that screen.
- Keep the app's real shell, navigation, type, spacing, and colors in the mockup. Change only the part under design.
- If the screen does not exist yet, use a screenshot of the nearest existing screen as the reference.
- Start from scratch only when Byron explicitly says to.

## Git commits

- On a branch other than `main`, create small, coherent commits as work progresses.
- Use useful checkpoint commits instead of accumulating a large diff.
- On `main`, do not create routine progress commits. Commit on `main` only when Byron explicitly requests it.
- Exception: in this repository (`bdw-agents`, Byron's global skills), always commit each change to `main` and push it right away. Skills are read live from here through the `~/.agents/skills` symlinks, so an unpushed edit is lost to other machines.
- Exception: a repository with no remote, where Byron works directly on `main`, has no PRs. In it, commit to `main` as work progresses, with the same small, coherent commits. Commit only your own changes. When a file also holds another session's uncommitted edits, put it in a separate commit and say so in the message.
- Before each commit, verify both Git identities are `Byron Wall <byron@byroni.us>`.
- Never use an agent, bot, Codex, or OpenAI identity for the author or committer.
- If either identity differs or is missing, set both identities for that commit. Do not change unrelated repository configuration.

## Multi-part work

- When a request has several separable pieces (a plan, "fix everything in this transcript", "10x these examples"), stack one PR per piece, with screenshots in each PR that changes UI. Open the first PR as soon as it builds, with `gh stack submit --auto`.
- Keep going through every piece without stopping to ask. Stop only for a product decision you can't make from the request, the code, or a sensible default.

## Stacked PRs

- "Stack PRs", "stacked PRs", or "a stack" means a real GitHub stack made with `gh stack`. A chain of PRs where each one targets the branch below it is not a stack.
- Use the `gh-stack` skill for the commands and their non-interactive forms.
- Build the stack with `gh stack init` and `gh stack add`. If the branches already exist, adopt them in order with `gh stack init <bottom> ... <top>`.
- Open and update the PRs with `gh stack submit --auto`. Do not use `gh pr create --base <other-branch>` for a layer. Fix titles and bodies, and attach screenshots, with `gh pr edit` after the submit.
- Keep the stack current with `gh stack rebase`, `gh stack push`, and `gh stack sync`.
- Merge with `gh stack merge <pr> --yes`. Do not use `gh pr merge` on a layer, and do not retarget a layer by hand with `gh pr edit --base`.
- Before you report, run `gh stack view --json` and confirm that every layer has a PR in the stack.
- If `gh stack` fails with exit code 9 (stacked PRs not enabled on the repository), stop and tell Byron. Do not fall back to a branch-to-branch chain without his approval.
- Repository docs mention stacks only for a real exception to these rules.

## GitHub pull requests and screenshots

- Do not ask about Auto-fix. Leave it off unless Byron asks for it.
- Load the `pr-description` skill before you write or change any PR body. This applies to all PRs, including stack layers and worker PRs.
- Use `gh` for GitHub PR creation, edits, and screenshot uploads. Do not use browser automation for these actions.
- Use `--body-file` for multiline PR descriptions.
- GitHub CLI 2.102.0 supports `--attach` on `gh pr create`, `gh pr edit`, and `gh pr comment`.
- Include screenshots in the PR description for every visible fix or UI change.
- Save screenshots under the project's `tmp/` folder. Upload them with `--attach`; do not commit screenshot evidence.
- `--attach` is the only upload path. Do not push screenshots to a separate assets branch, and do not ask Byron to drag files into the PR.
- Repeat `--attach` for up to 50 files per command. A file that the body does not reference is added to the end of the body.
- Match each Markdown image path exactly to its `--attach` path, relative to the shell working directory.
- Use `![alt](tmp/screenshot.png)` with `--attach 'tmp/screenshot.png#alt'`. Do not use `./` or only the basename.
- The body file location does not change the attachment path. Run these commands from the project root.
- Create a PR with a screenshot:
  ```sh
  gh pr create --base main --head codex/branch --title "Change title" --body-file tmp/pr.md --attach 'tmp/screenshot.png#Changed app view'
  ```
- Add a screenshot to an existing PR without replacing its description:
  ```sh
  gh pr edit 123 --attach 'tmp/screenshot.png#Changed app view'
  ```
- Repeat `--attach` for multiple images. Quote paths with `#` alt text.
- With matching paths, `gh` replaces the local Markdown image destination with the uploaded GitHub URL.
- After every upload or body edit, read the saved body with `gh pr view 123 --json body --jq .body`.
- Confirm every screenshot uses a GitHub attachment URL. Remove broken local references and duplicate images before reporting completion.
- Repair broken screenshots with `gh pr edit --body-file --attach`, using the same exact path in both arguments.
  Example body: `![Changed app view](tmp/screenshot.png)`.
  ```sh
  gh pr edit 123 --body-file tmp/pr.md --attach 'tmp/screenshot.png#Changed app view'
  gh pr view 123 --json body --jq .body
  ```
- For later body-only edits, preserve the uploaded GitHub URLs. Do not restore local image destinations without attaching those files again.
- An attachment failure can return a nonzero exit after creating the PR. Check the printed URL before retrying creation.
- Sandboxed network failures can produce false authentication errors. Retry with approved network access before changing credentials.
- Do not bypass an approval rejection. State the blocked action and its reason.

## Prose style

These rules apply to all prose you write: docs, commit messages, PR descriptions, reports, and replies.

Write the product name `srcly` in lowercase everywhere: UI text, page titles, headings, docs, posts, alt text, and the first word of a sentence. Never write "Srcly" or "SRCLY". Environment variables such as `SRCLY_CACHE_DIR` keep their capitals. Correct an old "Srcly" when you edit near it. Do not change recorded raw output or archived research.

Follow ASD-STE100 Simplified Technical English for technical text:

- Use approved words only. Each word has one meaning.
- Use one word for one idea. Do not use two words for the same thing.
- Write short sentences. Use 20 words or less for instructions.
- Use active voice. Write "Turn the switch", not "The switch must be turned".
- Write short paragraphs. Keep one topic in each paragraph.

Use an exception only when all these conditions are true:

- You write public-facing copy in Byron's voice.
- You use the `$write-byron-voice` skill.
- Clear voice evidence supports the specific deviation.

The skill does not permit a deviation by itself. Follow the global guidance when evidence does not support the deviation.

## Explaining complicated work

When you explain or propose complicated work, start with a short Problem / Solution / First step summary. Use it in replies, plans, task summaries, and PR descriptions for core changes. Put details after it, not before.

- **Problem:** Say what is wrong and why it happens (the mechanism, not the symptom). Give one or two real numbers for how large it is. Say who it hurts and how.
- **Solution:** Say what does the job instead, and why it can (what it already knows or has). Say what stays the same, so the reader sees the blast radius. Say what happens when the new part fails or is missing.
- **First step:** Name the cheapest step that proves or kills the idea before anything is built.

Rules:

- Keep each part to one short paragraph of 2-3 sentences. The whole summary fits on one screen.
- Use the bold labels exactly. Do not add more labels.
- Use the names the code and UI use. Define a term in a few words the first time, or leave it out.
- Use measured numbers only. If a number is an estimate, say "up to" or "about". If you have none, leave it out.
- Do not list options you will not pursue. Do not hedge.

Example:

> **Problem:** `srcly refs` misses callers, because it guesses which declaration a name points to by matching text. In srcly, about 8,100 references are guessed and up to 40,000 member calls are not resolved. An agent that checks callers before it deletes code can miss some of them.
>
> **Solution:** The TypeScript checker, which already knows what each name binds to, does that job instead. The ids stay the same, so links and the Imports graph do not change. If Node or the engine is missing, srcly uses today's index.
>
> **First step:** Measure whether the checker's walk is fast and small enough on a big repo before anything is built.

## Words for next time

- When Byron needed 3 or more messages to get one UI, diagram or code point across, end your final report for that work with **Say it faster:** lines.
- Give at most 2 lines: the domain term, one sentence he could have typed, and a link.
- Skip a term he already used. Skip the section when no term fits.
- Check `~/.agents/skills/byron-ui-taste/references/vocabulary.md` for the term first. Add the row when it is new.
