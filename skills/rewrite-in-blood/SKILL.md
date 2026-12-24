---
name: rewrite-in-blood
description: Find what is worth a rewrite in Blood (blood-lang.org), or do one: prove the output is the same, measure it against an improved original, and say whether to ship. Use for "should we rewrite this in Blood?", "what is worth a Blood rewrite?" (one repo or several, ranked), "rewrite in Blood", "try this in Blood", "port this to Blood", "would Blood make this faster", or a later migration of a trial that won.
---

# Rewrite in Blood

"Rewrite in Blood" is enough to start. The result is a decision with numbers: ship the improved original, ship Blood, or neither. "Blood is not worth it here" is a good result, and it can come at step 1.

**Scan:** a question, not an order ("should we rewrite this in Blood?", "what is worth it?"). Follow [references/scan.md](references/scan.md) and stop at a ranked list. Do not write Blood.
**Trial (the default):** work on copies outside the checkout. Do not change the project, push, or open a PR.
**Migration:** only when the user says to ship or migrate. Do the trial first if there is none, then follow [references/shipping.md](references/shipping.md).

If no part is named, take the slowest action a real user waits for. Ask only if two actions are equally likely and the choice changes the work.

Three facts to carry in, from a full-folder code scan (12 rounds, same output on 7 folders):

| Version | Elapsed | CPU | Peak memory |
|---|---|---|---|
| Original Python | 3.04 s | 16.0 s | 929 MB |
| Improved Python | 0.64 s | 5.0 s | 529 MB |
| Blood, whole path | 0.29 s | 2.0 s | 226 MB |

- Blood in place of **one part** gave almost nothing: 3.99 s against 4.07 s for improved Python, on a busier machine. Blood for the **whole path** gave 10x.
- The **improved original** got 4.7x with nothing new to package. That version shipped.
- The gain came from native threads and no objects per item. Expect less where the time is already in C, SQL, the network, or the browser's layout and paint.

## 0. Set up

- Work folder: `~/Projects/planning/tmp/tasks/TASK-NNNN/` when a task is in scope, else the session scratchpad. Report and evidence: the task's folder. Pin the project's commit and copy that part of the tree in as `base/`. Never edit `base/`. To time the whole action you may also need a full copy of the app with its dependencies.
- Write `report.md` from the start, and fill it in as you go.
- Set `S` to this skill's `scripts/` folder. Wrap heavy work in `python3 $S/gate.py work <cmd>` and every timing in `python3 $S/gate.py time <cmd>`. The lock is for the whole machine, so it can wait for minutes: run timings in the background, and try a new script under `work` first.

## 1. Profile, then choose the scope

1. Time the whole action as the user meets it: process start, imports, reading, work, building the result, writing it, and the caller's use of it. Use real inputs.
2. Split that time into stages. For work in parallel, use the stage's elapsed time, not its CPU. The `perf-lab` skill does both: stage times and flame graphs for programs, and click-to-paint times for a page.
3. For each candidate scope, work out the **ceiling**: `total / (total - stage + what must stay)`. What must stay is work already in native code and the cost to cross the boundary.
4. Take the scope that runs from the input to the final bytes, unless a smaller one has nearly the same ceiling.

Do a rough run first. If it already gives a ceiling under 1.1x, that is the answer: do not spend time on a careful profile.

**Stop here** if the best ceiling is under 1.5x, or if nobody would notice the time saved (the whole action is already under about 50 ms and runs rarely). Memory can be the reason to go on: say so, and measure it. The report is then short: Problem / Solution / First step, the stage table, the ceiling, the cheap fix in the original language if the profile shows one, and what would change the answer. Do not build lanes.

Details and traps: [references/scope-and-contract.md](references/scope-and-contract.md).

## 2. Fix the contract and the referee

Before any Blood, write in the report:

- the boundary as one function or command: input in, bytes out;
- what counts as the same output, and who reads that output and in what form;
- what happens on a bad input, a crash, a hang, and an input the new code does not handle;
- what the new code may not do: cache between runs, fit to the test inputs, drop a feature without saying so.

Write `judge.json` (format: `python3 $S/judge.py`), with a small input, real inputs, and hard ones. If the part is a function, give each lane the same small wrapper program, and keep the wrapper's own cost out of the claim. Then run `python3 $S/judge.py self judge.json`. **If the original does not match itself, fix that first.** Keep one real input aside that no lane is told about.

## 3. Get the toolchain

```sh
sh $S/toolchain.sh            # says if the pinned version is here; add --install to get it
```

Then read [references/blood-notes.md](references/blood-notes.md), `blood guide overview` and `blood guide language`. Blood differs from what you expect, and the guides come from the compiler you have. Copy `assets/starter/` as the first lane: it builds and runs as it is.

## 4. Build two lanes

- **Improved original:** the same rules, in the project's own language, with no new dependency. Do the cheap things the profile shows first: less work per item, no needless objects, results written where they are made, parallel work.
- **Blood:** the scope from step 1.

Pick the size:

- **Small** (one pure function or module, up to about 500 lines): build both yourself, the original first.
- **Large** (a whole path, several file types): one subagent per lane, with the briefs and the snapshot exchange in [references/two-lanes.md](references/two-lanes.md).

In both: read the original and write down its exact rules before you write Blood. Get the smallest input to match, then the real ones, then make it fast. Check and commit after each idea. Profile the Blood build as well: the first correct port is often slow for a silly reason.

## 5. Prove the output is the same

- `judge.py check judge.json blood` on every input. The fallback count must be what you expect. A crash that falls back to the original still says SAME.
- Run the hard inputs, then the one kept aside.
- Change one constant in the Blood lane and see the check fail.
- If the change is core logic and it may ship, run the `break-it` skill on it, with `codex-review` as second finder.

## 6. Measure

`python3 $S/gate.py time python3 $S/judge.py time judge.json 12 final.jsonl base improved blood`. Do the final run yourself, on final commits. Report elapsed, CPU and memory, with the range and the load. Then work out the gain **for the whole action** of step 1, not only for the part. For pictures, pass the rows to `perf-lab`: `perf.py add OUT --runs final.jsonl --arm-key lane --input-key input`.

## 7. Recommend

Start the report with **Problem / Solution / First step**, then the table, then:

1. **What ships:** improved original, Blood, or neither. Judge Blood by its gain over the **improved** original, not over today's code.
2. **What Blood costs here:** a pre-alpha compiler pinned to one version, a binary per platform, C glue where the library has gaps, and a fallback in the old language that must stay in step.
3. **What would change the answer:** a bigger input, a memory limit, a stable compiler.
4. Each idea tried with its measured gain, including the failures. Where the time goes now, and the lower bound with reasons.
5. What you did not check: other platforms, the real app, the full test suite.

Blood is worth shipping when it makes the **whole action** at least 2x faster than the improved original does, on something people wait for, or removes a memory problem, **and** the project can carry a binary. Otherwise ship the improved original and keep the Blood lane, its commit and its `judge.json` as the target to beat.
