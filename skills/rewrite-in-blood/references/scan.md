# Should we rewrite this in Blood?

Use this for the question before a rewrite: one repo ("should we rewrite this in Blood?") or several ("what is worth a Blood rewrite?"). The result is a ranked list with a call for each candidate. "Nothing is worth it" is a good result. Do not write Blood, change a scanned repo, or open issues in it. Work on clones.

With no repo named, take the one you are in. For "my repos", take the ones with commits in the last 30 days, and leave out work repositories.

## 1. Find what people wait for

A slow function that nobody waits for is not a candidate. Collect actions, not functions, from three places:

1. **Agents:** `python3 $S/waits.py REPO...` adds up a month of shell commands from the Claude Code transcripts. Look at the project's own programs in the list. Tests, `gh`, `git push` and one-off scripts are usually most of it, and no rewrite helps them. Reading 13 GB took a few minutes.
2. **Earlier performance work:** open issues, merged PRs with times in them, benchmarks in the repo, and task notes. Old numbers can be stale: a sync that took 33 s in the wait list took 1 s after a later fix.
3. **What stays open:** servers, watchers and editors' helpers that are running now. Use `footprint PID`, not `ps`: a server that `ps` showed at 7 MB held 1,860 MB, because macOS had compressed it. Memory that is held all day matters more than a short peak.

Ask also what a person clicks, what CI runs, and what a schedule starts. The transcripts do not show those.

## 2. Drop, with one line of evidence each

- The time is in C, SQL, git, the network, another tool, or layout and paint.
- It runs only in the browser. WebAssembly from Blood is not tested.
- It needs a library with no C version, such as the TypeScript checker.
- It already feels instant, or it runs a few times a month.
- The project cannot carry a binary for each platform. A tool that only this Mac runs has no such problem.

## 3. Profile what is left

Run it once, roughly, before you profile it with care. Then use `perf-lab` on real inputs: a typical one and the worst real one.

- Split the elapsed time of the whole action into the project's own code and what is outside it. Read the profile: a function that waits for a lock or a child process is not work.
- **Run the parts apart when they run at the same time.** Time the project's own part alone and the outside tools alone. The slower one is the floor.
- **Check that a cache works** before you blame the code under it. Run the command twice, then once more after an edit.
- For held memory, repeat the action five or six times and measure after each one. Growth is a leak or a cache with no useful limit, and a rewrite carries that bug along.
- **Then find the step that fills it.** Run the steps one at a time in one process, with `footprint` after each. Large JSON is the usual cause: 156 MB of JSON became 2.3 GB of Python objects, and the process kept most of that after it freed them. Try the step in a child process that exits. That is the cheap fix, and what the child still peaks at is what a rewrite can remove.
- Name the cheap fix in the original language, and measure it if it takes minutes: an environment variable, one field dropped, a filter before the program starts.

## 4. Rank

Write the numbers in `candidates.json` and run `python3 $S/ceiling.py candidates.json --md`. `--help` explains the fields. It gives the ceiling, a likely time, the minutes saved in a month, and a call: Blood, fix then Blood, fix, or leave. The call follows fixed rules from the numbers you gave, so read the profile again before you repeat it. Say so in the report when you disagree with it.

It puts the three known cases (`assets/known-cases.json`) in the right place from profiles made before any rewrite: srcly's whole scan (yes), its TypeScript analyzer alone (no), and gunk-patrol's map generator (no). If you change its rules, run it on those again.

## 5. Report

**Problem / Solution / First step**, the ranked table with measured numbers and the reason for each call, the dropped list, then what you did not check. For each "Blood", name the boundary: input in, bytes out. A "yes" goes to step 1 of [SKILL.md](../SKILL.md).
