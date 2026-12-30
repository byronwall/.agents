---
name: art-direction
description: "Turn an artist or art movement into a working visual style for any surface (data app, page, diagram, game, OG art): pick artists, build a measured mood board of real works, Codex comps, live builds, one-lever sweeps, gallery review. Use for \"make it feel like art\", \"inspired by <artist>\", \"Mondrian-style\", \"art direction\", \"inspo\", \"mood board\"."
argument-hint: "<surface: URL, route, component, screenshot> [-- artist, movement, or the feeling you want]"
---

# Art direction

Byron asks for a surface to "feel like art". This skill turns that wish into a style you can measure, build, sweep and review. It comes from the srcly Mondrian run (Dec 2026, [case study](references/case-srcly-mondrian.md)): a ChatGPT list of artists, then four live styles, then six rounds that each changed one lever, then one "calm color" model across the whole app.

## Three rules that decide most calls

1. **Every device has a job.** Each color, line weight, texture, pattern, gap or motion carries one fact: a metric, structure, a state, brand or a story. A key or the layout tells the viewer which fact. A device with no job reads as noise or as a bug. In srcly, paper grain looked "like blur or some sort of rendering error". Blue tiles were "confusing", because they meant nothing a viewer could name. In an app, art is restraint plus meaning.
2. **Borrow levers, not pictures.** A style is a set of independent levers: ground, color budget, palette, line system, subdivision, negative space, texture, pattern, type, key, motion, depth ([levers.md](references/levers.md)). Measure each lever in real works, then set each one in the product. Never copy or trace a specific artwork. (A request for faithful copies of public-domain work is a different job: use `post-to-tool`.)
3. **Measure the gap.** "It doesn't feel like art" usually has a number, and it can point either way. The srcly heat map was 13.6% saturated color plus 6.9% pastel tint, with orange, a hue none of the reference paintings use. Mondrian's grid works measure 1.4–7.1% color. The shipped calm map measures 3.9%. Journeys was the reverse: 96% one cool gray, no dark ink, every line 1px, and five hues spread over tiny chips. `art_metrics.py` gives these numbers in seconds.

## Phases

| Phase | Output | Byron's part |
| --- | --- | --- |
| 0. Ground | Brief, screenshots and metrics of the current surface | — |
| 1. Candidates | 5–7 artists, a shortlist of 3–4 directions | — |
| 2. Mood board | Real works, a contact sheet, measured palettes | Look at the sheet |
| 3. Style contracts | A lever table per direction | — |
| 4. Round 1: comps | One Codex comp per direction, from a screenshot of the real surface | Pick 1–2 |
| 5. Round 2: live | The picked directions live on real data, behind a URL flag | React live |
| 6. Lever sweeps | One lever at a time, 3 values | Pick each |
| 7. Reach | The style holds in every view, state and zoom; roll-out plan | Approve |
| 8. Review | Measured checks, fresh-eyes critic, taste check | Final read |
| 9. Record | DESIGN.md section, taste log, trial styles removed | — |

Do not stop between phases except where Byron has a part. Phases 1–3 run in one go, and he sees their result with the comps. Take "art means" from his request; do not ask him for it.

**When Byron names an artist,** skip the wide search in phase 1. Build three directions: the named artist, plus one quiet and one active contrast. When he names none, build three or four.

**Where files go.** With a task in scope: `~/Projects/planning/tasks/TASK-NNNN/art/` (`refs/`, `comps/`, `shots/`, `contracts.md`, `review.md`). Otherwise: `<repo>/tmp/art/<topic>/`. Reference artworks never go into a product repository's tracked files, or into any repository that is pushed: the planning workspace has no remote, so its task folder is fine. A scratch checkout for screenshots goes in `~/Projects/planning/tmp/tasks/TASK-NNNN/`, on its own ports (srcly: `scripts/dev-server.sh`, ports from `scripts/dev-ports.sh`).

**Load first.** `byron-ui-taste` in full. Its hard rules win over any artist: an artist does not license layout shift, padding, or a missing count. Read the repository's `DESIGN.md`. Load `dataviz` when color or size encodes values.

**Send files** with `SendUserFile`. If the session does not have it, open the image in the browser pane and give the path.

## By surface

The flow is the same for every surface. The jobs, what may change, and the live medium differ.

| Surface | Jobs a device can take | May change | Live medium in round 2 |
| --- | --- | --- | --- |
| Data app (treemap, graph, dashboard, table) | Metrics, categories, structure, selection, state | Color, line, ground, pattern, labels, key. Not the layout or the fonts. | Canvas: style objects in the real painter. DOM: CSS variables per direction. |
| Reading surface (docs, notes, reports) | Hierarchy, section, status, links | Ground, type scale, rules, color roles | CSS variables per direction |
| Page (landing, portfolio, project page) | Brand, story, reading order, the call to action | Everything, composition included. Type may change. | Real page per direction (`ui-mockups` method) |
| Diagram or map | Kind of node, flow, grouping, emphasis | Line system, node shapes, color roles, label style. Routing too, when the style is geometric (a tube map needs 45° and 90° edges). | A style object per direction, read by the renderer (draftably theme, SVG or canvas graph) |
| Game or illustration | Player state, danger, reward, world | Everything | The game's render loop, a flag per direction |
| Share image (OG card, poster) | Title, brand, one fact | Everything | Codex comp, then SVG or HTML |

On a page, a game or a share image, a device may carry brand or story instead of data. The rule still holds: name the job, or remove the device.

## 0. Ground

1. List every place the style may reach: each view, zoom level, scope and state. In srcly the treemap led, but the sidebar, the Graph, tooltips, Changes and the scatter plot all had to follow.
2. Screenshot the main view at its real width, and each other place once. Save them as `shots/0-current-<view>.png`. A view with modes (Journeys: Scenarios, Graph, step lanes) gets a shot per mode. When the app cannot show a state in one frame (a lit path zooms in), shoot the plain state and give the comp the real data for the state in words.
3. Measure: `uv run <skill>/scripts/art_metrics.py measure shots/0-current-*.png`.
4. Write a five-line brief in `contracts.md`:
   - **Surface and mode:** what it is, and whether people operate it, read it, are persuaded by it, or play it.
   - **The job:** what the user does there.
   - **"Art" means:** Byron's own words.
   - **Facts on screen:** the facts a device could carry (metrics, categories, structure, state, brand).
   - **Limits:** canvas or DOM, light and dark themes, the paint budget, fonts that must stay.
5. Diagnose the gap in numbers: color area, tint, hue count, `mark_hues` (hues in small chips), ink, line weights, unlabeled marks. Write it as a short Problem / Solution / First step. Too little can be the problem: no ink, one line weight, and color spread over tiny chips give the eye nowhere to land.

## 1. Candidates

1. Read [artists.md](references/artists.md). Pick 5–7 candidates that fit the surface, the facts it must carry and the mood Byron asked for. Always include:
   - the artist or movement Byron named, if any;
   - one quiet direction (Moss, Agnes Martin, Morandi);
   - one active direction (Broadway Boogie Woogie, Du Bois, Isotype), to show the range;
   - one candidate from outside the obvious movement.
2. For each candidate write three lines: **lends** (the levers it gives), **job** (what each borrowed device will carry), **risk** (how it fails on this surface).
3. Shortlist 3–4 directions. They must differ in levers, not only in hue. Four palettes on one line system are one direction.
4. Use `consider-contrast` only when two candidates are close.

## 2. Mood board

1. Fetch real works:
   ```bash
   uv run <skill>/scripts/fetch_art.py "Piet Mondrian: Composition" "Sophie Taeuber-Arp" --out <art>/refs --per 4
   ```
   The sources are the Art Institute of Chicago, the Met and Wikimedia Commons. Public-domain works download at full size. Other works download only as a 400px thumbnail marked `restricted`.
2. Open `refs/sheet.png` once and cut works that do not show the levers: works from before the style (Mondrian's 1916 farm scene), photos of objects, installation views, signatures, duplicates. Cut with `fetch_art.py --out <art>/refs --drop <file>...`; the sheet is rebuilt. Fetch by title (`"Artist: title words"`) to fill a gap. Works credited to a team or studio (the Du Bois charts list "Atlanta University students") need `--loose --sources commons`.
3. When the open collections hold nothing usable, say so, then use the first of these that fits:
   - A design with a published spec (a transit map's line colors, a brand guide, a standard): take the hexes from the spec, and link it.
   - A restricted thumbnail from step 1: measuring it on this machine is fine. Never send it on.
   - A public-domain artist with the same levers (for Marlow Moss, late Mondrian).
   - The levers from what you know, with one museum page linked.
4. Measure each kept work: `art_metrics.py palette <work>` and `art_metrics.py measure <works>`. Write the hexes and area shares to `refs/palettes.md`. These numbers set the contract. A hex from a chat answer is a guess; a measured one is evidence. Old paper yellows: Minard's map measures 55% "color", mostly paper. Take an old work's ground from `palette`, then lighten it for a screen.
5. Send the sheet to Byron with `SendUserFile`.

**Rights.** Reference works are for study. Never ship one, commit one to a product repository, or publish one. Pass only public-domain works to an image generator, and only as a palette and line reference. For a living artist, or one whose works are still in copyright, borrow levers only: no image to the generator, no signature motif, and no artist name in product copy.

## 3. Style contracts

Write one contract per direction in `contracts.md`, from [levers.md](references/levers.md):

| Lever | The works do (measured) | Product setting | Job | How a viewer learns the job |
| --- | --- | --- | --- | --- |
| Color budget | 1.4–7.1% color; red, yellow, blue | ≤ 6% color; red and yellow only | Red: worst 3% by weight. Yellow: next 5%. | Key strip: "CCN ≥ 79" |

Add the ground hex, at most three line weights, the type (the app's own tokens unless the surface is a page), and a **not borrowed** line, such as "no black slabs, no blue, no grain". A row with no job is dropped before anything is built.

Set **Layout: keep** or **Layout: change**. Keep is the default for an app: the data decides the layout. Change is right when a lever is geometric (a tube map reroutes edges to 45° and 90°; a Swiss grid moves regions) and on pages, games and share images. The comp prompt and the live build both follow this line.

## 4. Round 1: comps

1. Make one comp per direction from a screenshot of the real surface. Use the command and the prompt in [comps.md](references/comps.md). The comp keeps the content and the labels, and restyles by the contract: its exact hexes, color budget, line weights and layout line. A comp of a chart or diagram is fine here: Codex restyles a real screenshot, it does not draw the chart.
2. Run all comps at once in the background, one `codex exec` each, into `comps/r1-<letter>-<name>.png`.
3. Read each comp once. Reject a comp that moves the layout, invents data or drops labels, and run it again.
4. Make a contact sheet with the current screen as `R1-0`:
   ```bash
   uv run <skill>/scripts/art_metrics.py sheet shots/0-current.png comps/r1-*.png --labels "R1-0 current,R1-A Classic,..." --out comps/r1-sheet.png
   ```
5. Send the sheet with one line per label: the direction and what it trades off. Ask which one or two to build live. Comps only point the way: they are never shipped and never measured as the result.

## 5. Round 2: live

1. Build each picked direction live, in the real app, on real data, on a branch `art/<topic>`. Commit small. Open no PR until one direction wins and the trials are removed (phase 7); then the branch becomes the PR, as in srcly. This differs from `ui-mockups` on purpose: a live style is real code in the real painter, not throwaway mock markup.
2. Put every direction behind a URL flag (`?art=moss`). Also give an in-page picker when a reload is slow (srcly rescans on every load).
3. Canvas surface: one style object per direction, read by the real painter (srcly: `artStyles.ts` and `paintArt`). DOM surface: one set of CSS variables per direction, or the `ui-mockups` method for page-scale changes. Diagram: one style object per direction for the renderer; with **Layout: change**, the routing or layout step reads it too.
4. Give Byron the live URL for every flag value in the same message. He should never have to ask "what is the URL?".
5. Screenshot each direction at one fixed size, measure it, and put the numbers under each image: color %, tint %, hues, unlabeled colored marks.
6. **Prove the default is untouched.** Without the flag, every view is pixel-identical to the base, and a trial control (a style switch) shows only when the flag is in the URL. Method and gotchas: [live.md](references/live.md).
7. Check hover and every other state you can reach now, not in phase 7: one shot per state. A lit or hovered state is where labels collide.
8. Run the measured checks of phase 8 part 1 on these shots (`budget`, `cvd`, label contrast) and fix what fails, then stop. **Do not sweep before Byron reacts.** Phase 6 starts with the lever he reacted to first.

## 6. Lever sweeps

When Byron picks a direction, change **one lever at a time**: three values, with everything else fixed, each behind a flag value (`?pat=dots|density|pips`). Begin with the lever he reacted to first. srcly swept style, then texture (grain was removed), then pattern kind (corner block, stripes, dots, inner frame), then dot form (size, density, count). Each sweep ends with his pick and a line in the taste log.

What the srcly sweeps taught:
- A second channel must read at a glance. **Counted marks beat compared marks.** Pips (1–3 squares) won. Dot size, dot density and line thickness were too hard to compare.
- **Less ink wins.** Density and size variants "paint way too much ink and are overwhelming".
- A second channel carries a fact unrelated to the first: color for complexity, dots for churn.
- Strong patterns (stripes) take over from color. Patterns that are too quiet (a corner block) get missed.

## 7. Reach

Before it ships, the style must hold everywhere it reaches. Check each item at real scale, on real data:

- **Every view, zoom and scope.** Color means the same thing at every zoom, or the key says what changed ("per function"). srcly's file view was "a wall of empty boxes": no function reached a file's red line.
- **Equal values share a color.** A strictly worse value is never calmer. srcly once showed two bands that both read "CCN 13".
- **A calm scope stays calm.** Ranking alone colors the worst item even when nothing is bad. Set a minimum value for color.
- **Labels:** every colored or marked thing has a text label, or is too small to hold one. Count the unlabeled marks and report the count.
- **The key is always on screen and explains itself.** Put it in one strip with the controls that change it. Remove controls that the design should own: srcly removed the Pattern picker and kept "Shows", the value behind the dots.
- **States:** hover, selected, empty, loading, error, N/A, and the dark theme. If the style is light-only, say so. Take one screenshot per state (`shots/final-<view>-<state>.png`): the critic in phase 8 sees only screenshots, so a hover-only key needs its own shot.
- **One model, many surfaces.** When the style spans several surfaces, derive all of them from one model (srcly: `nodeSignal`). Add a dev check that compares the surfaces on real data (srcly: `?signalcheck`). That is core logic, so the global review rules apply (`break-it`, `codex-review`).
- **App-wide roll-out:** run `software-design-sleuth` (intent, shape, plan), then stack the PRs.
- **Retire the trials.** When one direction wins, remove the others and their pickers. Ship the style under a name that says what it does ("calm color"), not the artist's name.

## 8. Review

All three parts must pass. Report each one. Follow [review.md](references/review.md).

1. **Measured.** Run `compare` against the kept works and `budget` with the contract's numbers. Run `cvd` on the signal colors and the ground. A pair under ΔE 20 passes only when a second cue (a hatch, a label) also separates them. Check label contrast in the app: 4.5:1 for text on a colored fill.
2. **Fresh-eyes critic.** Start one subagent (Opus: this is judgment work) with only the kept-works sheet, the contract, the brief, and before and after screenshots of every view. Give it no code and no build history. It returns the rubric scores and a ranked fix list, and marks each device as "reads as art", "reads as noise" or "reads as a bug".
3. **Taste.** Check each `byron-ui-taste` hard rule and each line in [taste-log.md](references/taste-log.md).

Fix the material findings, at most two rounds, then show Byron the result with the review table.

## 9. Record

1. Add an **art direction** section to the repository's `DESIGN.md`: each lever with its token and its job, the color budget, the key rule, and what is not borrowed. srcly's "Metric color: calm by default" section is the model.
2. Add Byron's reactions from this run to [taste-log.md](references/taste-log.md) with the date and his own words. When a reaction comes up in two runs, add it to `byron-ui-taste` as a rule.
3. Every PR gets side-by-side before and after images for each view (`pr-description`).
4. Commit and push the taste log at once: `git -C ~/.agents add skills/art-direction && git -C ~/.agents commit && git -C ~/.agents push` (the global rule for this repository).

## Other skills

| Need | Skill |
| --- | --- |
| Codex invocation for comps | `codex-visual-assets` |
| DOM mockups in the real app, round labels | `ui-mockups` |
| A new product world with no artist named and no current look | `impeccable` new-work, not this skill |
| A close call between two directions | `consider-contrast` |
| App-wide roll-out plan | `software-design-sleuth` |
| Polish after the style lands | `10x`, then `100x` |

## Things Byron should never have to say

- "How do I see it live? What is the URL?" Give the URL for every flag value.
- "I don't like the grain." No texture without a job.
- "All the colored things need labels." Label every mark, or count the ones that are too small.
- "The legend needs to be visible at all times." The key is always on screen.
- "Why does the inside-a-file view lose all its color?" Check every zoom and scope in phase 7.
- "How do I end up with two bands both at 13?" Equal values share a color.
- "The controls are on opposite sides of the screen." The key and its controls share one strip.
- "Too much ink." Default to the quietest form that still reads.
- "Make it consistent across the whole app." One model, derived everywhere.
