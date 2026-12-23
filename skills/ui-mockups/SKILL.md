---
name: ui-mockups
description: "Build UI mockups as real HTML inside the running app with its own tokens, components and data, so they look like screenshots of the finished feature. Use for mockups, \"mock it up\", design directions, \"show me some options\", mockup rounds, phases 2-3 of `prototype-run`, UI with no approved mockup, or writing or reverse-engineering the brief for one."
---

# UI mockups

Build each mockup inside the real app. Load the real page, then build the new part into it with the app's own HTML, tokens, components and data. The result looks like a screenshot of the finished feature, not a sketch of it.

Why this works: a reviewer reacts to what he sees. A mockup in the real shell, with real type, spacing, colors and data, shows the real trade-offs (what fits, what crowds, what reads at a glance). A drawing or a generated image hides them. Byron's words after three prototypes: the mockups were "really, really good", and the unlock was "telling the mock-ups to go load the real site's HTML and then to go build the mock-up using the same HTML".

The picked mockup then becomes the most important design artifact of the feature. A build is held to it, pixel for pixel. The mockup's HTML is a good reference for components, but the build's markup does not have to match it.

This skill is app-agnostic. Take the app's facts (how to start it, its ports, its design rules, where its data comes from) from the repository's agent instructions or from a local overlay that the calling skill names.

## Before you start

- Load `byron-ui-taste` in full, and its `references/dense-apps.md` when the screen has records, tables or charts to explore. Answer that file's "Plan the depth" questions in the round's notes before you draw. Load `dataviz` when a mockup has a chart. Read the repository's design rules and its token file; the app's explicit choices win over both skills. For a new app or a new kind of feature, get the reviewer's preferences before round 1 and write them down.
- **Start from a brief.** Read [references/briefs.md](references/briefs.md) and the closest representative brief it lists. Fill in its parts from the reviewer's message, his past rounds and the app, and ask only about the gaps. The two that cost the most when missing are how he goes through this work today and how he gives his answer. A mockup round with no intent produces pretty guesses.
- Pick the folder where the mockups land: the task folder in a planning workspace (`<task>/mockups/`), or `docs/mockups/<topic>/` in the repository when there is nothing else. Screenshots never go in the app's source tree.
- `codex-visual-assets` and other image tools are for raster art. Do not use them for these mockups.

## Who builds what: one lead, parallel builders

A round costs tokens mostly through calls on a long context, not through the code written. In TASK-0110 one Opus thread built two rounds: 3.35M input-token units in 36 minutes, 66% of it cache reads of a 166k–369k context. Round 1 alone took 52 calls at an average of 247k. Split the work so the long, careful context stays small:

1. **Fresh lead.** Start the mockup work in its own session, or after a clear. Give it the task ID and the intent, not the history of the search that came before. The lead holds the intent, the reviewer's reads and the write-ups, and never needs the mock code in its context. End each round with run state in the task. When the lead is past about 150k and the reviewer's read will come after the prompt cache expires (an hour), start a parked fresh lead for the next round (its brief: wait for the read, then continue from the task's run state) and point the reviewer to it, instead of resuming a context that sat idle.
2. **The lead keeps the judgment.** It reads the real page (step 2), probes the data, mounts the switch and the mock switcher (step 3), and writes the kit once: shared components, the switcher's list of mocks, `mockdata.json`, a `shoot.sh <label> [width]` script, and a README in the mock folder with the port, flag and screenshot command. Round 2 reuses the kit.
3. **One spec per view, about 15 lines:** the jobs it supports, the layout at the main width, which data fields it shows, what a click on each kind of thing does and where its detail opens, and one hard case.
4. **Builders in parallel.** Start one Sonnet subagent per view, all in one message. Each edits only its own file (the lead pre-creates a stub per label in the switch), runs the type check and `shoot.sh`, looks at its own screenshot at half scale, fixes it, and returns the path, what did not fit, and what it changed from the spec. Builders do not edit the kit.
5. **One painter, one builder.** When every direction hooks the same shared code (one canvas painter, one animation layer), parallel builders would edit the same file. Start one builder subagent for the whole round instead. It reads the reviewer's own words in the intent and feedback sections, reads the painter at the hook points the kit names, writes one module with a branch per label, type-checks, shoots every label with the kit, looks at its own shots at half scale, fixes what's broken, and returns the paths, each label's trade-off line and what it couldn't show. Give it the model the workspace's routing policy names for mockup builds; a builder stronger than the lead is fine, since the code quality is made here. Send fix passes to the same builder with `SendMessage` while the round is open, and start a fresh one for the next round.
6. **Review a contact sheet.** The lead joins the screenshots into one image (`magick montage r1-*.png -geometry 1600x1000+8+8 -tile 2x r1-sheet.png`) and reads it once at about 1600px wide. Zoom with a crop only where detail matters. Send fixes back to the same builder with `SendMessage`.
7. **Full-size images go to the reviewer, not into the lead's context.** Send them with `SendUserFile` and link them in the task. Read a screenshot once, at the smallest scale that answers the question, and never re-read it.

For a single quick mockup (below), skip the builders; the lead does it directly.

## 1. A scratch checkout on its own port

1. Make a scratch checkout of the app (a worktree or a clone) named for the topic, such as `mock/<topic>`. Follow the repository's rule for worktrees and branches. The checkout is local and is never pushed.
2. Start the app on its own port. Before you choose one, check that sibling sessions are not using that port. Do not share a writable data store with another server: a mock server that writes can break another session's data.
3. Record the checkout path, the port and the data source in the mockups section, so the next round and the build can find them.

## 2. Read the real page

1. Open the screen that the feature lives on (or the nearest existing screen) in a browser. Read its DOM and its source: the shell, the panels, the components and the tokens it uses.
2. List what the mockups will reuse: panel chrome, headers, tables, lists, chat composer, hover cards, menus, charts, empty and error styles. A mockup that rebuilds one of these by hand drifts from the app, and the build then copies the drift.
3. Choose the data. Use the app's real data or fixture when it has what the feature needs. Otherwise hard-code data that has the app's real shape and realistic values: real-looking names, long values, many rows. Never use lorem ipsum or `Item 1`, because they hide what a real value does to the layout.

## 3. Mount the mockups in the real page

1. Put all mock code in one folder, such as `src/mock-<topic>/`: one component per mockup and one shared data file.
2. Add one small switch to the real page that renders a mockup when a URL hash or query flag is set, for example `#mock=r1-a`. With no flag, the app is unchanged. The flag value is the mockup's label, so a URL always names exactly one mockup.
3. **Mount the mock switcher, every time.** The reviewer never has to know a URL: "we need to render a little dev icon in the bottom left corner of the screen that just lets you switch between the different mocks… You click on it, it then pops open with a list of the available mocks and a summary of what they are." Copy [`assets/mock-switcher.ts`](assets/mock-switcher.ts) into the mock folder (no framework, no dependencies) and call `mountMockSwitcher` once at the app root, so the icon is there on every page, with or without a mock open.
   - List every mockup by topic, with a plain name, one sentence on what it does and what to try, whether you recommend it, and every extra state as its own link. The first row goes back to the app with no mock.
   - The list is part of adding a mockup: one that isn't in it doesn't exist for the reviewer. Update it in the same edit that adds, renames or drops a label, in every round.
   - Keep it quiet: a faint 24px icon that covers none of the app's own controls and moves nothing. If the app has a control in that corner, raise the icon just above it.
   - Before you hand over, start from the plain URL, open each row and state from the icon, and look at what comes up.
4. Render each mockup inside the real shell. Replace or add only the part under design; keep the navigation, the other panels and the page around it real.
5. Use the app's own components and tokens: its CSS variables or theme values for color, type, spacing, radius and shadow. Add no new colors, fonts or sizes. When a direction needs something the app does not have, build it from the app's tokens so it looks native.
6. Make a mockup interactive only where the interaction is the point (a hover card, an open menu, a step through a list). Drill-in is such a case: when the options differ in what a click does, build the first click, the next one and the way back, because he judges depth by clicking ("Open live. Ooh, I really like that option", Dec 2026). Otherwise a static state is enough, with each important state as its own label or flag.
7. **Build it live when HTML can't stand in.** When the feature is a transition or an animation, or the surface is drawn by a canvas or WebGL painter, build each direction as a flag-switched layer in the real painter, fed by the app's real data path, in a scratch checkout cut from the branch the reviewer names. One mock folder, one switch, labels and screenshots still apply. Settle it once, as the last of the intent questions, never as a separate stop: "Mock or live? I'd build round 1 live on `<branch>` because `<reason>`; it stays scratch unless you say it becomes the prototype." Ask even when the answer looks obvious; it costs nothing in a list he is already answering.
8. Never commit, push or open a PR from these edits. They are throwaway. Keep the scratch checkout until the build is done, because the build uses the mock code as a reference. When the reviewer calls a mockup "the prototype" or asks to get it implemented, ask in one line, before the next round, whether the scratch checkout becomes the prototype's branch (`prototype-run` Phase 6) or stays scratch.

## 4. Round 1: breadth

1. Build **3 to 5 mockups, each a fundamentally different direction**. Vary what it emphasizes, the layout, the structure, where it lives in the app, how the user gets to it, and how they move through it. Never vary the theme. Five color schemes of one layout are one direction.
2. Give each one a short name and one line on its direction and one on what it trades off. The trade-off is what makes the reviewer's choice informed.
3. **Say what the person is doing.** One line per option: what they came to find out, what on the screen answers it, and how they'd know what to click next. ("What's on screen, and the options they have next… and then how they know to choose the correct option", Dec 2026.)
4. **Say how it fits with its neighbors.** When an option shares a space with an existing screen or another mockup, say when each one shows and which replaces which. Two good mockups for one space, with no rule between them, got "when do we show one versus the other?" (Dec 2026).
5. **Start from what he already praised.** Search earlier rounds and prototypes for the same job first, and make one option the direct descendant of the best one, named in its `From:` line.
6. Match the round to the choice. A small or settled choice gets one option (see "A quick mockup"), not a round. When the brief already settles the layout, draw one version of it, and options only for what the brief leaves open. When he says he needs to think about it, stop: no further round until he asks.

### Labels

Label every mockup so that the label is unique across all rounds: `R1-A`, `R1-B`, … in round 1, then `R2-A`, `R2-B`, … in round 2. Use the same label in the flag (`#mock=r2-a`), the screenshot file name (`r2-a-<name>.png`) and the text. The reviewer answers by voice-over ("A is good, but…"), and a plain `A` in round 2 is ambiguous.

## 5. Screenshots

Add `shot` to the URL (`#mock=r1-a&shot`) so the switcher's icon stays out of the picture.

1. For each mockup and each important state: navigate to its URL, then resize the window, then take the screenshot. A blank tab can't be resized, so always navigate first.
2. Take a screenshot at every width the feature can live at: a wide desktop, a narrow panel or split view, a phone when the app supports one. A layout that only works at one width is a finding.
3. **Motion.** For a transition, shoot frame strips with a script (headless Playwright, since the browser tool can't hold a 60 ms cadence): about 12 frames 60 ms apart from the trigger and 8 frames 40 ms apart from the dismissal, tiled into one image per label (`r1-a-motion-open.png`, `r1-a-motion-close.png`). When the feature waits on data, add a flag that holds the data back (`&slow=6000`) and shoot the wait. Look at each strip once, at half width or less; the full-size strip goes to the reviewer.
4. Use one fixed size per width across all mockups (for example 1600×1000 at 2x), and state the size in the mockups section, so the reviewer compares like with like.
5. **Show the whole screen.** Every option's main picture is the full window, never a crop: "we can't do partial images" (Dec 2026). A close-up is an extra beside it, never in place of it.
6. Save each one to the mockups folder as `r<round>-<letter>-<name>[-<width>].png`.
7. Browser traps: run JavaScript as its own call, never as a placeholder inside a batch of actions; take a fresh screenshot before you click by coordinate after the page changes; prefer element refs, read from the current page.

## 6. Show them and record the read

**General first, then specific.** He compares every option at once, then enlarges one. Show all of a round's pictures together, as large as they fit, with each option's name and trade-off above its picture. Never make him open or flip through options to see them: "it shows me everything all at once, which is exactly what I want"; flipping, "I'm probably going to get lost or confused" (Dec 2026). He gives most feedback as a screen recording, so keep labels visible on screen and put related options next to each other.

When the mocks are live, hand over one link, the plain app URL, and say to click the icon in the bottom left corner. Don't hand over a list of `#mock=` URLs.

0. **In a Planboard workspace, write the round into one file per screen**, `tasks/TASK-NNNN/mockups/<screen>.md`, instead of a section of the task. Planboard's Mockups page and viewer read these files, so the reviewer compares options, leaves notes and links a recording there. The format is under Mockups in the [workspace template](https://github.com/byronwall/planboard/blob/main/examples/workspace/AGENTS.md): `## Round N, YYYY-MM-DD`, then `### R1-A Name` with one line of direction, `- Trade-off:`, `- From:`, `- Recommended: yes`, `- Live: <url with the flag>`, and each picture as `![<case>, <width>](file.png)`. Use the same case names for every option in the round. One file per screen, not per round: add round 2 under round 1, with `- Changed:` lines naming the words that asked for each change. After his read, write `- Read:`, `- Verdict:` (picked, blended or dropped) and `- Heard:`; read any `- Note on …` and `- Recording:` lines he left. Add `## Built, YYYY-MM-DD` with a screenshot once it ships. Link the file from the task, run the workspace's `lint`, and send him `http://localhost:4173/?view=mockups&task=TASK-NNNN`. Steps 1 to 3 below then need only a paragraph on how the round was built, and the praised list.
1. Without Planboard, write a **Mockups, round N** section where the reviewer reads: one paragraph on how they were built (checkout, flag, port, data, screenshot size), the images in a row, and a table with label, direction and trade-off. Show it to the reviewer and ask which directions to push. Don't pick for him.
2. Record his read under **Round N feedback**: for each label, kept, dropped or blended, with his words where they decide something. Record concerns as concerns; round 2 has to answer each one.
3. Keep a **praised list**: every mockup he liked, by label, with his words. The list travels with the feature. Each praised mockup is built later, or is named as deferred with a reason. A shape that quietly drops a mockup he liked leaves him asking "where's that version?" after the build.

## 7. Round 2: depth

1. Build **5 to 10 mockups** that blend and deepen what he liked: two or three per kept direction, plus one distilled recommendation that combines the best of them. When he keeps one direction and asks to perfect it, round 2 is that one label deepened (`R2-A`), with every concern answered and the hard cases (item 3) as their own flags, not blends nobody asked for.
2. Answer every concern from round 1, and list the changes as bullets at the top of the round ("links are no longer blue", "the facts are a table instead of cards").
3. Show the **hard cases**: long and short values, many items and one item, the empty state, loading, an error, a gnarly input, the narrowest width. A mockup that only shows the happy path makes the build guess the rest.
4. When the feature is a flow (click here, land there), draw how the views connect with a `draftably` diagram, and put the screens in the order a user meets them.
5. Record his read and update the praised list the same way. Usually he says "go scope it" after round 2. Run a third round only when he asks.

## 8. Coverage pass against the shaped plan

When a shape or a plan exists for the feature, check that the mockups cover it before anyone approves it.

1. List every UI piece the shape calls for: each surface, panel, state and way in (for example, a chat beside a new object, a context menu on a row, an empty dashboard).
2. Next to each one, name the mockup label that shows it.
3. A piece with no clear mockup is a gap. Mock it now by the method above, or name it in the approval request as "not mocked". A gap found after the build is much more expensive than one more mockup.

## 9. The picked mockups are the build's reference

1. Keep a **Picked mockups** list: the label, its screenshot, and its flag in the scratch checkout, for each surface and state to build.
2. Hold the build to the pixels. Compare each built screen with its picked mockup **side by side**, at the same width and state. Every visible difference is fixed, or the task records a real reason for it. A build that comes in different from, or short of, a mockup the reviewer approved is a gap in expectation, even when the build is good.
3. Use the mockup's HTML as a reference for components and structure. Do not copy the mock code wholesale; the build follows the app's real data flow, state and component rules.
4. A choice between designs is a choice among mockups. A council or a build session never invents a new visual. UI that no mockup covers is mocked first by this method, then built as drawn, and listed as "not from an approved mockup" in the build's summary.

## A quick mockup for one new surface

When work already under way needs one surface that no mockup shows (a feedback round settles on a new view, mode or panel), skip the breadth round. Make **one best-guess mockup** by steps 1 to 3 and 5: in the real page, with the app's tokens and data, at the width it lives at. Base the guess on the closest praised mockup or existing view and on the intent, not on a literal reading of a passing phrase. Show the screenshot with a line on what it assumes, take the reviewer's read, and only then build it. Label it in the round's sequence (`R3-A`). A guess that's wildly off costs minutes as a mockup and a rebuild once it's built.

## After a win: keep the brief

When he calls the built feature a win, offer to write the brief that would have asked for it in one message, and add it to the representative briefs. The steps are under "Adding one" in [references/briefs.md](references/briefs.md).

## Things the reviewer should never have to say

- Mockups are real HTML in the running app, with its tokens, components and data.
- Directions differ in structure, not in theme.
- Labels are unique across rounds.
- The live mocks have a switcher icon in the bottom left corner that lists every mock with a summary, so he never needs a URL.
- Every decision includes a "leave it as is" choice, and each mockup says where in the UI it appears (layout, panel, how to get there).
- All options of a round are visible at once, whole and large, with their words above them.
- Every option says what the person is doing, and when it shows instead of its neighbor.
- Every width the feature can live at has a screenshot.
- The hard cases are in round 2, not discovered in the build.
- A flow has a diagram of how its views connect.
- Every mockup he praised is built or named as deferred.
- Every shaped UI piece has a mockup, or the approval says it doesn't.
- The build looks like the picked mockup, or says why not.
- A new surface mid-build gets one quick mockup before it is built.
- Mock code is never committed, pushed or put in a PR.

## Where everything lands

| Artifact | Path |
| --- | --- |
| Mock code | `src/mock-<topic>/` in the scratch checkout only |
| Mock kit (shared components, data, switcher list, `shoot.sh`, README) | `src/mock-<topic>/` in the scratch checkout only |
| Screenshots | `<mockups folder>/r<round>-<letter>-<name>[-<width>].png` |
| Rounds, feedback, praised list, picked mockups, coverage | Sections of the task or the mockups README |
| Flow diagram | Beside the task's other diagrams, embedded in the round 2 section |
