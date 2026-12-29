---
name: perf-lab
description: "Load this before you time, profile or explain anything slow, even one command. It answers \"why is X slow\", \"show me before and after\", \"make X faster\", \"is this PR faster\", \"what made it slower\", \"flame graph\", \"benchmark\", memory growth, slow clicks or page loads, \"what is it waiting for\", what uses the CPU, event loop stalls, locks, pools and slow awaits, with one CLI in place of your own timing script. It draws a one-page report: before/after bars, flame graphs, a worker timeline, memory over time. Python, Node, native programs and browser pages on this Mac. Not for slow CI or tests (`test-speed-quality`) or freeing memory (`memory-free`)."
---

# Perf lab

Do not write a timing loop, a profiler script or a chart. Earlier work did that 67 times, and the new code is where the wrong numbers came from. `scripts/perf.py` times versions in turn, counts every process, compares the output on every run, and draws one page.

```bash
P=~/.agents/skills/perf-lab/scripts/perf.py     # macOS, Python 3.11 or later, nothing to install
python3 $P --help
```

## Why is it slow?

Start with `why`, for a program that computes and for one that waits: a command, a server, a click, workers, locks, many awaits. It records every async step and samples the CPU of a stock Node, Python or browser program. It gives each microsecond one cause and one culprit, names the function that uses the CPU, and says what a fix would save. `--native` does this for C, C++, Rust, Swift and Go. Read [references/why.md](references/why.md) first.

```bash
# perfly: github.com/byronwall/perfly, on npm
npx perfly why -- node build.js                                                # a command: its functions and its waits
npx perfly why --port 3000 --drive 'node load.mjs' -- node server.js
npx perfly why --url http://localhost:3000 --click '#save' -- node server.js   # click, request and service, linked
npx perfly attach :3000 --seconds 10                                           # a Node server that already runs
```

It explains. It does not time a change: use `run` below to prove that a fix is faster. If `npx perfly` cannot run (it needs Node 24.2 or later), use `stacks`.

## Steps

1. **Write the question and the scope.** Time what a person waits for (the whole command, click to paint). A part that is 5x faster can leave the whole unchanged.
2. **Pick the inputs.** Use the real one that is slow, one normal one and one large one. One click took 34 s where every other click took 0.7 s.
3. **Look first.** Run one arm, record its stacks, and read the page before you change code. Use `why` for the cause. Use the flame graph to see the shape of the CPU time, or for a program that `why` cannot record.
4. **Measure before and after** with `run`. Give each version its own folder (a worktree or a clone), built the same way.
5. **Record both** with `stacks`, write the `report`, and open it.
6. **Answer** with the number, the range, the scope, and what proved the output the same. Say which part of the time is left.

```bash
python3 $P run OUT --arm before='node /path/before/cli.js {input}' --arm after='node /path/after/cli.js {input}' \
  --input small=/data/a.json --input real=/data/b.json --question "Is the new parser faster?"
python3 $P stacks OUT --input real
python3 $P report OUT          # writes OUT/report.html
```

- The first arm is the base. One arm alone is fine for "why is this slow".
- `{out}` in a command is a file it can write to. The output compared is that file, else stdout.
- A command that exits 1 on purpose, such as a checker that finds problems, needs `--exit 1`.
- Exit code 3 means that the outputs differ. If the difference is allowed (a date, a set's order), filter it: `check OUT --canon 'jq -S .'`. This times nothing again.
- Put the folder in the task's assets when a task is in scope, else in `tmp/`.

## Choose the command

| Question | Command |
|---|---|
| Why is this command, request, click or job slow? | `why`, then read the first findings and open the page |
| Which request blocks the others? Is a lock or a pool too small? | `why` |
| Is B faster than A? | `run` with two arms |
| Is it faster on all our files? | `run --inputs 'corpus/**/*.json'`, which adds a row for all of them together |
| What does a flame graph of it look like? | `run` with one arm, then `stacks` and `report`. `--stage NAME=REGEX` groups functions into stages. |
| What did each of my changes give? | one arm for each step, in order, with `run --steps` |
| Which commit made it slow? | `commits OUT --repo . --range good..bad --cmd '...' --build '...' --find` |
| How did it change over time? | the same without `--find` |
| Is a click or a page load faster? | `scripts/browser.mjs` as the arm: read [references/browser.md](references/browser.md) |
| I have the numbers already | `add OUT --runs file.jsonl --arm-key lane --input-key repo` |
| I have a profile already | `stacks OUT --arm before --input real --profile trace.json` |
| What do my own phases take? | print `PERF {"parse_ms": 12.5}` on stdout. `--metric parse_ms` makes it decide the verdict. |

## Read the result

- **Trust the verdict word, not the median.** "faster" and "slower" mean that the 95% range of the paired ratios is clear of 1. "no clear difference" is an answer: say it, or add rounds. Do not quote a percentage from 3 runs. Decks that looked 20-45% slower after 3 runs were 2% slower after 10.
- **"other cores"** is what the rest of the Mac used during the runs. Above about 2, run it again later, or compare CPU seconds.
- **"OUTPUT NOT THE SAME"** comes before any speed. A program that fails early is fast.
- **`stacks` is for shares, not times.** The recorder slows the program.
- **Memory** is the footprint of the whole process tree, as Activity Monitor shows it. `ps` and a JavaScript heap number can be far too low.

## Traps

- **A clone is not ready to run.** Install and build it first, and run the command once by hand. Inside another pnpm workspace, use `pnpm --ignore-workspace install --offline`.
- **A wrapper can be the cost.** Time the program without `pnpm`, `npx` or a shim too. `pnpm links` took 9.7 s, and the program inside it 1.5 s.
- **Not the same build.** Check that both folders have their dependencies installed. A missing `node_modules` once made a check fail early and look fast. Dev servers and React StrictMode do about double the work.
- **Warm against cold.** One warm-up round is not counted. For a cold time, clear the cache before each run with `--before CMD`, which is not timed. Say which one you measured.
- **Under about 50 ms,** process start hides the change. Repeat the work inside one process and print `PERF`.
- **Shell wrappers.** Name the real program in the command. Programs that Apple signs (`/bin/sh`, `/usr/bin/env`, `/usr/bin/python3`) refuse the recorder.
- **A fallback can hide a crash.** If a new version falls back to the old code, the output is right and only the time is wrong. Count the fallbacks and print them as `PERF`.
- **A server** is not an arm by itself. Start it first, and time a client command. Its own CPU and memory are then not in the numbers.
- **Other sessions share this Mac.** Timings wait for each other. Run builds and test suites as `python3 $P wait -- CMD`, so they do not overlap a timing.

## What it cannot do

Who holds memory inside a heap (take a Chrome heap snapshot), GPU time, a real phone, disk or network waits by name, and Linux. Python below 3.14 shows native functions but not Python ones: use `cProfile`, or run it on 3.14.
