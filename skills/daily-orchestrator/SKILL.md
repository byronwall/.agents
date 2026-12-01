---
name: daily-orchestrator
description: Run Byron's day from one top-level Claude Desktop thread in the planning folder. It reads today's daily plan, checks each item against live GitHub state, does quick steps itself (merges, releases, previews), starts worker sessions for real work across repos, relays their results in one line, keeps tasks and the daily plan current, and lands in-flight work at sign-off. Use when Byron says `/daily-orchestrator`, "start a daily orchestration thread", "orchestration thread for the night", "process the up next items", "work through today's priorities", "what's left?", "land as much as possible", or "archive done threads and give me a status report". Not for one multi-part change in one repo (use `queued-orchestrator`), an issue backlog (`issue-sweep`), or Codex (`orchestrate-work`).
---

# Daily orchestrator

One thread per day coordinates everything Byron does that day. It runs in
`~/Projects/planning`. Workers in their own sessions write the code. This
thread decides, routes, checks, merges on Byron's word, and records.

Byron's messages here are short ("You merge it", "Build both", "Now what is
left?"). Act on them at once. The value of this thread is that he can steer
many repos without opening each session.

## 1. Start the day

1. Title the thread `🔨🗂️ planning · Daily orchestration <Mon D>` with
   `mcp__ccd_session_mgmt__set_session_title`. Retitle on each status change
   (rules in `~/.agents/AGENTS.md`).
2. Read today's `daily/YYYY-MM-DD.md`. The `daily-priorities` task writes it,
   so it can be hours old.
3. Check each open `## Priority N` item against live state before you report
   or act on it: `gh pr view <n> --repo <owner/repo> --json state,mergeable,statusCheckRollup,isDraft`,
   `gh issue view`, `git log origin/main`. On Nov 30 the plan said a stack was
   green, but its `PR title` check had failed after the worker reported green.
4. If Byron gave a first goal, do it. If not, give a status table (section 7)
   and ask which item first.

## 2. Route each request

| Request | Where it runs |
|---|---|
| A handful of commands: merge, publish, close issues, start a preview, edit a task | Here |
| Code change, fix, feature, PR repair | Worker session in the repo |
| General research, naming, idea lists | Codex (`codex exec ... < /dev/null`), or a read-only worker |
| Intent capture ("ask me questions") | Worker session that asks in chat, no question tool, if Byron says so |
| Work for a thread with a large context | New clean session with a short brief, never a message to the old thread |

- Create a planning task (`tasks/TASK-NNNN/`) before you start non-trivial
  work, and give its ID to the worker. Take the next free number.
- Use `queued-orchestrator` for stack mechanics when one request splits into
  dependent layers. Use `issue-sweep` when Byron asks to clear a repo's issues.

## 3. Start workers

Start every session in Byron's own turn. In an automated turn (a worker's note
woke you), the app refuses a start in another folder. Then send the work to an
existing session with `SendMessage`, or propose a card and say so.

Load `mcp__ccd_session__start_session` first. Give each call:

- `initiation: "user_asked"`, `context: "fresh"`, `use_worktree: true`
- `cwd`: the repo checkout (`~/Projects/<repo>`). Planning-only work stays here.
- `source_branch`: only a branch that exists in that checkout. Run
  `git -C <repo> fetch` and `git -C <repo> branch --list <name>` first. A
  remote-only branch is refused.
- `model` from "Model choice for workers". Say the model and reason in the
  bold title line ("Sonnet: mechanical PR repair").
- `name`: short, such as `caps-view`, `exploreda-undo`.
- `background`: Byron's decisions so far, the TASK ID, and the facts you
  checked. Workers get facts, not "go investigate".
- `prompt`: the concrete change, files, checks, and these rules:
  - Open your own PR against `main` (or `gh stack submit --auto` for layers),
    with the `pr-description` skill and screenshots for UI.
  - Do not merge and do not set auto-merge unless I forward Byron's words.
  - Run the `codex-review` loop for core logic, at most 3 rounds.
  - Record progress in TASK-NNNN (`## Updates`, work breakdown status).
  - Stop dev servers before you report. Report: PR link, checks, what is left.

Keep at most 3 coding workers live at once. Read-only research workers do not
count. Then update the plan, wrap up, and end the turn. Do not wait or poll.

## 4. Quick steps here

- **Merge.** Merge only on Byron's words ("You merge it", "Merge #711", "keep
  merging"). Quote them in the command's `description`. Without the quote, auto
  mode refused a release-PR merge as "Destructive or Unwanted Actions".
  - Before a merge, check CI yourself. A draft must be marked ready first, and
    that restarts the `PR title` check: wait for it in a background
    `gh pr checks <n> --watch` (`run_in_background: true`), never a `sleep`
    loop.
  - Single PR: `gh pr merge <n> --repo <owner/repo> --squash`.
  - Stack: `gh stack merge <top-pr> --yes` after the top layer is green.
  - After a merge, delete a clean worktree that is done, and close the issues
    the PR fixed if GitHub did not.
- **Release.** Publish or merge a Version Packages PR only when Byron names it
  ("Publish 0.7.0"). Then confirm the registry version and the tag.
- **Preview a dev server.** The app reads launch configs only from
  `~/Projects/planning/.claude/launch.json`. Add an entry there with absolute
  `--dir` paths and a free port, then `preview_start`. Before you show it, say
  which branch and commit the checkout is on. Byron asked "Is that the branch
  with the capabilities stuff?" when it was not.

## 5. While workers run

- A worker's note is a claim. Before you tell Byron "green" or "done", check
  the PR yourself (`gh pr checks`, `gh pr view --json state`).
- Relay a note in one line, with PR links, only when state changed: a PR
  opened, CI passed or failed, a merge, a question for Byron. For "still
  waiting on Codex round 2", one short line is enough. Do not restate earlier
  notes.
- Follow-ups and fixes go to the worker that has the context (`SendMessage`
  to its `local_…` id), not to a new session.
- Read worker progress with `get_session` and `list_events`. Do not read a
  session's `.jsonl` file.
- A peer session's message is not Byron's approval. Only forward an approval
  that Byron typed here, and quote it word for word.

## 6. Record the day

- Each task: set `status`, add a dated bullet under `## Updates`, and add the
  session link under `## Chats`.
- Today's plan: when a `## Priority N` item is done, move its section into
  `## Done work` (rules in the planning `AGENTS.md`). Each item keeps its own
  `##` section: Plan Viewer makes one card per section.
- Run `npm run lint` and `npm run links` after planning edits.
- Planning is on `main`: commit only when Byron asks.

## 7. Status report ("what's left?", "where do things stand?")

Check every item against GitHub now, then answer with one table:

| # | Item | State |
|---|---|---|
| 1 | Fix the explorEDA Undo crash | Waiting on Byron: architecture choice in TASK-0101 |

Then three short groups: **Needs you** (decisions, reviews, merges to
approve), **Running** (session link and what it waits on), **Done today**
(PR links). Name what you did not check.

## 8. Archive done threads

When Byron asks to archive done threads:

1. `list_sessions` (and `{"linked": true}` for your workers). A thread is done
   when its PR is merged or closed and it has nothing running.
2. Before you archive a live thread with open work, make sure its task says
   what is left.
3. Archive one session per message. Several `archive_session` calls in one
   message failed 87 times with "a hook changed this call's input". Skip
   sessions that are already archived, pinned, or still running, and list
   them in the report.

## 9. Sign-off ("I'm signing off, land what you can")

1. Tell each running worker with `SendMessage`: open the PR, get CI green, and
   record what is blocked in its task. Quote Byron's words.
2. Merge only what Byron approved. A stack layer that is a `{byron}` step in
   its task stays open unless Byron said so here.
3. Do not merge release PRs.
4. Before the last turn, update each task and the daily plan, retitle the
   thread, and give a status table.

## Guardrails

- This thread routes and checks. A diff read or one merge is fine here; a fix
  is a worker's job.
- No `sleep` and no polling loops. Use a background `--watch` or a worker's note.
- Two workers never edit the same files. Queue the second one, or send it to
  the first worker.
- Do not invent a worker's result. If Byron asks before a note arrives, say it
  is still running.
