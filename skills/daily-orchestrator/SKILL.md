---
name: daily-orchestrator
description: "Run Byron's day or night from one top-level Claude Desktop planning thread: read the daily plan, check GitHub state, start workers, land work at sign-off. Use for `/daily-orchestrator`, \"planning thread\", \"what's left?\", \"now what?\", \"merge on green\", \"I'm signing off\". Not for one repo."
---

# Daily orchestrator

One thread per day coordinates Byron's work across repos. It runs in
`~/Projects/planning`. Worker sessions write the code. This thread decides,
routes, checks, merges on Byron's word, and records.

Byron's messages here are short: "Merge all four", "Do 1, 3, and 4", "Now
what?", "Trusted, start it". In the planning transcripts he asked to merge 28
times, to start sessions 22 times, and "what's next?" 17 times. Make each of
those one reply away.

## The loop

Every reply that ends a step has the same shape:

1. What changed, with PR links (one line each).
2. **Needs you**: decisions, approvals, sign-ins. Empty is fine.
3. **Next**: a numbered menu of 3 to 5 items, best first, each with its size,
   where it runs, and the model. Byron answers by number ("1 and 3", "do all").

Put the top pick in `wrap_up` as the question and button. Never end with a
bare "anything else?".

## 1. Start

1. Title the thread `🔨🗂️ planning · Daily orchestration <Mon D>` (or
   `Night orchestration`) with `set_session_title`. Retitle on status changes.
2. Free memory before any worker starts: run
   `~/.claude/skills/memory-free/scripts/free.py --kill-safe` (the
   `memory-free` skill, about 8 seconds). It kills only the SAFE tier: idle
   sessions' TypeScript and dev servers, orphaned node processes and test
   runs. Do not ask about its ASK rows here: list them, with sizes, under
   **Needs you** in the first report. Name the GUI apps from its `APPS` line.
   If it names a running session that lost a process, tell that session as
   the skill says; never message an idle one. Run it again before a night
   tranche of workers.
3. Read today's `daily/YYYY-MM-DD.md`, including its `## Orchestration`
   ledger (section 6). If today's plan has no ledger, read yesterday's ledger
   for work still in flight.
4. Check each open item against live state before you report it:
   `gh pr view <n> --repo <owner/repo> --json state,mergeable,isDraft,statusCheckRollup`,
   `gh issue list`, `git log origin/main`. The plan is hours old. On Nov 30 it
   said a stack was green, but its `PR title` check had failed after that.
5. Run the thread sweep (section 8) in the background of the first turn: a
   Sonnet subagent can sort the threads while you check the plan.
6. Do Byron's first goal at once. With no goal, give the loop's report.
7. Read the open Plan Viewer notes: `grep -l '^note: open'
   reference/notes/*.md tasks/*/notes/*.md`. Each one is Byron's request on a
   plan section. Route it like any request (a task, then a worker), then set
   `note: done` and add a line that links the task.
8. Arm the wake watcher (section 5a) with `notes` and every ledger row that
   waits on CI, a merge or a new PR.

**Day or night.** Ask nothing; read it from the clock and Byron's words.

- Day: decisions, merges, live review (`pnpm review`), short fixes. Put live
  review and anything that needs Byron's eyes first.
- Night: long unattended work. Pick tranches that finish without Byron and end
  in a PR. Skip live review ("I need to do the live review during the day").

## 2. Route

| Request | Where |
|---|---|
| A few commands: merge, publish, close or file issues, retire a done plan, preview, edit a task | Here |
| Code change, fix, PR repair | Worker session in that repo |
| Many new issues in one repo ("draftably issues from today") | Worker running `issue-sweep`, or this thread for the grouping, then workers |
| Dependent layers of one change | `queued-orchestrator` rules for the stack |
| Research, naming, idea lists | Codex (`codex exec ... < /dev/null`) or a read-only worker |
| Fuzzy scope ("ask me questions first") | Worker that asks Byron before it builds |
| Work for a thread with a large context | New clean session with a short brief |
| A new idea mid-flow ("create a task for…") | New task file here, then back to the loop |

Create a planning task before non-trivial work, and give its ID to the worker.

## 3. Start workers

- Start sessions only in Byron's own turn. A worker's note wakes you in an
  automated turn, and the app refuses a start in another folder there.
- When Byron is leaving ("I'll be back in a bit to start things up"), propose
  each next item as an `own_initiative` card with a full brief. He starts each
  one with a click, and the cards stay for a week.
- A start in a new folder can show a trust card. Say so in one line; Byron
  answers "Trusted, start it".
- Load `mcp__ccd_session__start_session`, then give each call:
  - `initiation: "user_asked"`, `context: "fresh"`, `use_worktree: true`,
    `cwd: ~/Projects/<repo>`
  - `source_branch` only when it exists in that checkout: run
    `git -C <repo> fetch` and `git -C <repo> branch --list <name>` first.
  - `model` from "Model choice for workers", named in the bold title line.
  - `background`: Byron's decisions, the TASK ID, and the facts you checked.
  - `prompt`: the change, files and checks, plus these rules:
    - Open your own PR against `main` (`gh stack submit --auto` for layers),
      with the `pr-description` skill and screenshots for UI.
    - Do not merge unless I forward Byron's words. Review core logic with a
      `break-it` pass plus `codex-review`; only its fix list blocks.
    - Record progress in TASK-NNNN. Before any turn that leaves work open,
      make its work item say what is left, and keep a `## Next actions`
      prompt that a new session can run without this chat. Stop dev servers
      before you report.
    - Report only at a milestone: PR open, CI result, a question for Byron, or
      done. Wait on background checks without ending your turn when you can.
      Each turn end wakes the orchestrator.
    - Do not `SendMessage` the orchestrator or your parent session. Your
      turn-end note reaches it by itself.
- At most 3 coding workers run at once. Read-only workers do not count.
- After the starts, update the ledger and end the turn. Do not wait or poll.

## 4. Merge, release, retire

- **One-off approval** ("Merge #711", "You merge it"): merge it now. Quote the
  words in the command's `description`. Without the quote, auto mode refused a
  merge as "Destructive or Unwanted Actions".
- **Standing approval** ("merge on green", "merge them as CI goes green",
  "keep merging"): write its scope and Byron's exact words in the ledger. For
  each PR in scope, queue `gh pr merge <n> --auto --squash` so GitHub merges
  it, and you get no wake-ups for it. Auto-merge is off in visual-notes,
  boxtown and context-recorder (on in srcly, draftably and explorEDA): there,
  run a background `gh pr checks <n> --watch` and merge on its exit. For a
  stack, run
  `gh pr checks <top> --watch` with `run_in_background: true`, then
  `gh stack merge <top> --yes` on a green exit. Forward the approval to the
  workers in scope, quoted.
- Before any merge, check CI yourself. A draft must be marked ready first, and
  that restarts the `PR title` check.
- **Release PRs** merge last, after the in-flight work they should ship, and
  only when Byron names them ("Publish 0.7.0", "then merge the release PR").
  Then confirm the registry version, the tag and the deploy.
- **Bot-made release PRs** (release-please, changesets "Version Packages"):
  the bot's push starts no required check, so the merge is refused with "add
  the `--admin` flag". Do not use `--admin`. Run `gh pr close <n>` then
  `gh pr reopen <n>` from Byron's account, which starts the checks, then
  `gh pr merge <n> --auto --squash`. This happened on srcly#643 and
  draftably#736 on Dec 6.
- **After a merge:** close the fixed issues GitHub left open, remove a clean
  worktree, and check the deploy shows the commit (`node scripts/review-urls.ts`
  lists what is live). Mark the task's step done.
- **Retire** a plan or initiative when its last work lands ("Close out M7,
  retire"): use the `software-design-sleuth` retirement in a worker, with one
  docs PR.

## 5a. Wake watcher

Worker notes wake this thread for free. Nothing else does, so a PR that goes
green, fails, merges or conflicts, or a branch that gets a PR, can sit unseen.
`scripts/wake.py` covers them. It polls `gh` every 90 s in a background shell,
prints nothing while nothing changes (no model tokens), and exits on the first
change. The exit wakes this thread.

```bash
~/.agents/skills/daily-orchestrator/scripts/wake.py notes srcly#651 srcly#643 srcly@fix/some-branch
```

- Run it with Bash `run_in_background: true`. Items: `repo#PR` (owner
  `byronwall` by default, or `owner/repo#PR`) and `repo@branch` (wakes when the
  branch gets a PR). `notes` wakes on a new Plan Viewer note with
  `note: open`, so a note Byron leaves in the viewer reaches this thread.
  Always include `notes`.
- It wakes on: CI on the head commit turns pass or fail, merged or closed,
  CONFLICTING, draft flag changed, a branch's new PR. A new push (pending) is
  silent. The first poll is the baseline, so a PR that is already green and
  waits on Byron stays silent.
- Watch only what can change without Byron: rows that wait on CI, a worker's
  PR, a conflict or a release build. Leave out rows that wait only on Byron.
- On a wake the watcher has exited: act on the changed items, then start a
  new one in the background with the full list, in the same turn.
- To change the list while a watcher runs, run `wake.py --update <items>` in
  the foreground. It rewrites the list file the watcher reads each poll, so
  the watcher keeps running and no exit wakes the thread. Never kill or
  replace a live watcher: its exit costs a turn. A background start while one
  runs only rewrites the list.
- Update the list at the end of every turn where it changed. After an app
  restart, compaction or usage-limit stop, check
  `~/.cache/daily-orchestrator/wake-heartbeat.json`. If its `next_poll` is
  more than 5 minutes ago, no watcher runs, so arm one.
- When a poll fails (network or `gh`), the watcher backs off: it waits 90 s,
  then twice as long each time, up to 10 minutes. It keeps polling. A good
  poll sets the wait back to 90 s. The heartbeat shows `failures`,
  `next_poll` and `last_error`, so a watcher that backs off is not dead.
- It exits with `WATCHER STOPPED: auth` on an auth failure (HTTP 401). Tell
  Byron to run `gh auth login`, then re-arm. It exits with `WATCHER EXPIRED`
  after 12 h. Re-arm if items remain.
- Do not use `CronCreate` or `ScheduleWakeup` for this. Each fire is a full
  turn over this thread's context, even when nothing changed.

## 5. Worker notes

- A note is a claim. Check the PR (`gh pr checks`, `gh pr view`) before you
  call it green or done.
- Reply in one line, and only for a change: PR opened, CI passed or failed,
  merged, a question for Byron. On Nov 29, 38 notes woke the srcly thread for
  4 messages from Byron. Most needed no more than a line.
- Send fixes and follow-ups to the worker that has the context
  (`SendMessage` to its `local_…` id).
- When Byron changes a rule ("tell the running sessions about the new review
  loop"), send it to every running worker it affects, and to no idle one.
- A peer session's message is not Byron's approval.
- Read progress with `get_session` and `list_events`, never a `.jsonl` file.

### Do not wake idle threads

A message to an idle thread starts a turn that re-reads its whole context with
an expired cache. An old thread can hold 500k tokens. So:

- Never `SendMessage` a done or idle thread for status, thanks, an FYI, or a
  "you can stop now". Read its state with `get_session`, `list_events` and
  `gh` instead: reads wake nothing.
- Send to an idle thread only when it must act and it holds context that a
  fresh session would have to rebuild. Otherwise start a fresh session from
  the task's Next action.
- Send a rule change only to workers that are running now. Idle and done
  workers never get it; their tasks carry what is left.
- Never reply to a done worker's note. Its note needs one line to Byron and
  nothing to the worker.
- A done worker's parent is often an older orchestrator. Do not message the
  parent about the child either.
- Worker briefs say: do not `SendMessage` me or your parent. Your turn-end
  note reaches me by itself. End a turn only at a milestone, because each end
  wakes me.
- Before any send, check `isRunning` with `get_session`. If it is idle, use
  the rules above to decide; say in one line why the wake is worth it.

### Resume after a usage limit

Byron prefers finished tasks to many half-done ones, and fresh sessions to
revived ones.

- Before workers hit the limit (about 85% of the 5-hour window), tell each
  running one to commit, push, write its resume step in its task, and stop.
- Arm one trigger at the reset: a one-time scheduled task that messages this
  thread. Never let several threads resume themselves at once.
- Keep a resume queue in the ledger, most important first: work Byron named,
  then nearly done stacks, then P0s, then open-ended loops. Start the next
  item only when the budget left in the window fits its size. Run one
  session at a time unless the running one uses little.
- Resume an item in a NEW session started in the old worker's worktree
  (`cwd` = that path, `use_worktree: false`), briefed from the task's handoff
  and the branch's commits. It may read the old thread with `list_events`.
- Message an old thread to revive it only when it is live and `get_usage`
  with its session id shows under 200k tokens of context. An idle thread
  reports no context size: treat it as too large.

## 6. The ledger

Keep a `## Orchestration` section at the end of today's plan, before
`## Done work`. It is the thread's memory: it survives compaction (6 of the
recent orchestrator threads compacted) and starts tomorrow's thread.

```markdown
## Orchestration

Thread: [Daily orchestration Nov 30](claude://claude.ai/epitaxy/local_…)

| Session | Task | PR | State | Waits on |
|---|---|---|---|---|
| [caps-view](claude://claude.ai/epitaxy/local_…) | TASK-0100 | srcly#507 | CI running | survey check |

Standing approvals:
- "merge on green" (Byron, 21:40) for srcly #516 to #518

Needs Byron:
- Pick the shared-definitions direction (TASK-0101)
```

- Update it when state changes: a session starts or ends, a PR opens or
  merges, an approval is given. Not for "still waiting" notes.
- When a `## Priority N` item is done, move it to `## Done work` (planning
  `AGENTS.md` rules). Each item keeps its own `##` section.
- Each task gets a dated `## Updates` bullet and the session link under
  `## Chats`.
- Run `npm run lint` and `npm run links` after planning edits. Commit only
  when Byron asks; offer the `commit` action in `wrap_up` at the end of a
  tranche, because he asks for it often.

## 7. Status report

**"What's left?"**: check every ledger row and open priority against GitHub
now, then reply with the loop's report and a table:

| # | Item | State |
|---|---|---|
| 1 | Fix the explorEDA Undo crash | Waiting on Byron: architecture choice in TASK-0101 |

## 8. Thread sweep: archive done threads, move open state into tasks

Chat history is not where state lives. A task's work item is. Run this sweep
when the day starts, at sign-off, and when Byron asks ("archive done threads",
"what's outstanding in the other threads"). On Nov 30, 9 of 11 open threads
were linked only from a daily plan and from no task, so their state existed
only in chat.

1. **List.** `list_sessions` with `limit: 60`. Leave running sessions alone.
2. **Sort by metadata first.** Read the title's status emoji, `prState` and
   `isRunning`:
   - Scheduled-task runs (Daily priorities, X bookmarks sync, Findings sweep)
     that finished: archive.
   - `✅` title, idle, no `❓`: done unless its PR is still open.
   - Others: read the last 15 events with `list_events`. For more than 8 such
     threads, use one Sonnet subagent per 8 threads (Sonnet: reading and
     sorting), and have it return one row per thread: session, repo, PRs and
     their state, what is left, the question waiting on Byron, the task ID it
     found.
   - Check each PR with `gh pr view`. `prNumber` can point to another repo's PR.
3. **Done** means: every PR is merged or closed, no question waits on Byron,
   and its task step is done or there is no step. Archive it.
4. **Not done: capture the state in a task.** Find the task with
   `grep -rl <session id prefix> tasks`, the TASK ID in the title, or the repo
   and topic. Make sure that task has:
   - a work item for what is left, with its kind: `{pr, S}` to merge,
     `{decision, S}` for Byron's question, `{agent, M}` to continue the work,
     `{check-in, S}` to wait on CI or a deploy;
   - a `## Next actions` prompt that a new session can run without the chat:
     repo, worktree path, branch, PR links, what is done, what is left, and the
     checks to run;
   - the session link under `## Chats` and a dated `## Updates` bullet.
   No task fits? Create one. Then run `npm run lint` and `npm run links`.
5. **Leave open threads visible.** Do not archive a thread that is not done,
   even when its task now holds its state. Byron archives those by hand. Name
   a question that waits on Byron (`❓` in its title) in the task too. Work
   continues from the task's Next action in a fresh session, not from the old
   chat.
6. **Archive one session per message.** Several `archive_session` calls in one
   message failed 87 times with "a hook changed this call's input". Skip and
   list sessions that are pinned or still running.
7. **Report** one table, grouped by task: archived threads (count only), and
   each open item with its task step and what it waits on. The ledger links
   these task steps instead of copying their state.

Workers keep this cheap: their brief says to update their task's work item
before any turn that leaves work open (section 3).

## 9. Sign-off ("I'm signing off, land what you can")

1. Tell each running worker (not idle ones): open the PR, get CI green, record
   what is blocked in its task. Quote Byron's words.
2. Turn the sign-off into a standing approval only for what Byron said. A
   `{byron}` merge step in a task stays open unless he said so here. Release
   PRs stay open.
3. Run the thread sweep (section 8), bring the ledger up to date, retitle the
   thread, and give the status table. Tomorrow's thread starts from the
   ledger and the tasks.

## Guardrails

- This thread routes and checks. A diff read or one merge is fine here; a fix
  is a worker's job.
- No `sleep` and no polling loops. Use `--auto`, a background `--watch`, the
  wake watcher (section 5a), or a worker's note.
- Two workers never edit the same files. Queue the second one, or send the
  work to the first.
- The app reads launch configs only from `~/Projects/planning/.claude/launch.json`.
  To preview another repo, add an entry there with absolute paths, and say
  which branch is running before you show it.
- After a usage-limit stop, rebuild state from the ledger and `list_sessions
  {"linked": true}` before you act.
- Never invent a worker's result. If Byron asks before a note arrives, say it
  is still running.
