# Round 1 comps with Codex

One comp per direction, made from a screenshot of the real surface. For flags, the model and the output-path rules, see `codex-visual-assets`.

## Command

Run one call per direction, each with `run_in_background`, all in one message:

```bash
mkdir -p "<art>/comps"
codex exec -m gpt-6.3-astra --skip-git-repo-check -s workspace-write \
  -C "<art>" -o "<art>/comps/r1-b-codex.txt" \
  -i "<art>/shots/0-current.png" \
  -- 'Use $imagegen (built-in image_gen tool). <prompt>. Copy the final PNG to ./comps/r1-b-moss.png. Reply with only the saved path.' < /dev/null
```

- **Put `--` before the prompt.** `-i` takes several files, so without `--` it swallows the prompt as a file name, and Codex exits with "No prompt provided via stdin".
- Add a second `-i` with one **public-domain** reference work only when its palette or line system is hard to put in words. Never attach a restricted work.
- `< /dev/null` closes stdin. Without it, Codex can wait forever.

**When a call fails** or writes no file, read the end of its log:
- `model_not_found` or "Model metadata … not found": the CLI is too old. Run `brew upgrade --cask codex`. Do not switch models.
- "No prompt provided via stdin": the `--` is missing.
- An auth or network error: tell Byron; do not retry in a loop.
- Otherwise run that one direction again, at most twice. Do not stop the round for one failed comp: send the others and name the missing one.

## Prompt

Fill in every bracket from the direction's contract. Keep the order: what to keep comes first, because image models drift away from the layout.

```text
Image 1 is a screenshot of <app>'s <view>. Keep its layout, every region, every
label and every number exactly as they are. Do not add, remove or move any element.
Do not invent data.
[Image 2 is a <artist> painting. Use it only as a reference for palette and line
weight. Do not copy its composition.]

[Layout: change only] Keep every node, label and connection, but reroute and move
them as follows: <e.g. edges run only at 0, 45 and 90 degrees, stations evenly spaced>.

Restyle only <the region under design, e.g. "the treemap area right of the sidebar">.
Leave the app's toolbars, sidebar and other panels exactly as they are.

Restyle that region as "<direction name>", inspired by <artist or movement>:
- Ground: <hex>. Alternate neutral: <hex>.
- Color: only <hex> (<job>) and <hex> (<job>). Colored area at most <N>% of the
  screen. Everything else stays on the ground.
- Lines: <weights in px> in <hex>, square ends, flush junctions. Thicker lines mark
  bigger boundaries.
- Labels: every colored area keeps a readable text label in <the app's font>.
- Key: <where and what it says>.
- Not allowed: <the contract's "not borrowed" line, e.g. grain, gradients, blur,
  soft shadows, black slabs, blue>.
Output one full screen at the same aspect ratio as image 1.
```

## Read the comps

Read each comp once, at the smallest size that answers the question. Reject and run it again when it:

- moves, adds or drops a region;
- restyles chrome outside the region under design (the first srcly test comp gave the sidebar and toolbars heavy black borders when the prompt said "the screen");
- changes or invents labels and numbers (look at three labels you know);
- breaks the color budget at a glance;
- adds something the contract does not allow.

**State the data for any state the comp shows.** When the screenshot is the plain state (no path lit) and the comp should show a lit path or a selection, give the real values in the prompt: which surfaces, which step numbers, which counts. Otherwise the model invents them.

**One comp per direction per mode.** When the surface has modes (a graph and a list), run each direction on each mode in parallel, and put the modes in rows of the sheet.

With **Layout: change** in the contract, replace "Keep its layout" with the layout clause above, and check the comp for dropped nodes and labels instead of moved ones.

## Present

Make a sheet with the current screen first:

```bash
uv run <skill>/scripts/art_metrics.py sheet shots/0-current.png comps/r1-a-*.png comps/r1-b-*.png comps/r1-c-*.png \
  --labels "R1-0 current,R1-A <name>,R1-B <name>,R1-C <name>" --out comps/r1-sheet.png
```

Send it with `SendUserFile`. Then write one line per label: the direction and its trade-off. Ask which one or two to build live. Do not measure comps as results: a generated image's colors drift, and only the live build counts.
