---
name: post-to-tool
description: "Turn a post, book, artwork, natural thing or written brief into an interactive creative tool that people love to touch and would share, then release it: find the subject's rule, prove one gesture, plan the nine views, fill the set, sweep it, show Byron. Use for `/post-to-tool`, \"read this tweet and build a tool for it\", \"make a tool like Pattern studies / Color studies / Snow Studies\", \"the next tool\", \"absolute banger of a tool\", \"faithful reproductions and riffs\", \"more like art, less like software\", or a small creative tool made to post about. The video comes after, with `reply-video`. Not for a feature in an existing app (`prototype-run`) or a new style for one (`art-direction`)."
---

# Post to tool

Someone posts something beautiful. Byron wants a tool that lets people play with it, and then a video that brings them to it.

**What he loves: a beautiful thing with a real rule inside it. It is alive when you arrive. You touch it where you are looking, you see what will happen before you commit, and it answers in its own material. Then there are endless more of them, and one is yours.**

Read [references/loves.md](references/loves.md) before you think of a concept. It has his own words, what he removes, and what never landed. Then read [references/audience.md](references/audience.md): most people who arrive hold a phone.

Snow Studies had most of the rules below, in a loaded skill, and he still sent about 50 requests. So **a gate here is a thing to run and look at, not a thing to agree with.** Put the evidence for each gate in the task folder. His notes should carry only taste.

## Steps

Open a task first. Load `byron-ui-taste` before step 3.

1. **Collect.** Read the post, its thread and related posts. Save every source to disk at full size, with its link, maker and date. Mark each one: may copy (public domain: in the US, published more than 95 years ago), or may only inspire. Spend about 10 minutes on prior art: use the best three tools that exist, and write **what nobody has**. For snow it was "you cannot edit a crystal's past", and that idea survived every round.
   *Gate:* a source sheet with one numbered cell for each file, and the gap in one sentence.

2. **Write the concept sheet.** One page, sent to Byron. Continue without an answer.
   - **The subject and its rule,** in one sentence each: "a crystal keeps its weather in rings". If there is no rule, say what a person learns or gets instead (Color studies takes any photo apart). An effect with neither did not land, so tell him.
   - **The touch:** what a hand does to the work, and what comes of it. Then a small table: what click, drag, a click on empty space, scroll, pinch and hover each do. One meaning for each, and no two compete.
   - **The nine views** ([below](#the-nine-views)): one line for each, or "no" with a reason.
   - **The look:** what the work is made of, and its light. Say where the controls go, and why.
   - **The first five seconds** of the video, which are the touch.
   - **A brief from Byron wins** over this skill. Where its interface goes against a rule here, name it on this sheet in one line with what you would do, and build what the brief says until he answers. Views that the brief leaves out go on a "later" list. A stop that the brief names is a real stop: judge the work against the sources that it names, show him, and wait.

   *Gate:* the sheet is sent before interface code.

3. **Prove the touch.** Follow [references/first-touch.md](references/first-touch.md): two gestures on the real renderer, a six-frame strip of each, and a fresh tester who brings their own wishes.
   *Gate:* the tester's first act on the work gives an answer that they wanted, within 10 seconds, and the strip tells the story with no words. After two failed rounds, send Byron both strips.

4. **Prove the look, or the copy.**
   - *Always:* render the best item in three or four looks, as large stills on one sheet, with letters. Check the material: does it read as ice, ink or paper, and not as plastic?
   - *When the request says faithful, exact or reproduce:* take the hardest typical source to a finished pair, the source beside what the tool draws, at one scale. Trace from the file or fit to it. Do not draw from what you see on a screen. **Before the first trace, and again on the first pair, ask a model that did not build it for the best approach to a one to one match:** [references/copy-review.md](references/copy-review.md). Decide what a **part** is, a thing that a person can name, and group a trace into parts now.

   *Gate:* send Byron the sheet or the pair, and the live address with the touch in it. He likes to play early: the first versions of Pattern studies and Snow Studies ran in about 30 minutes. Then continue, unless his brief has a stop here. For a copy, a fresh subagent also gets the two pictures without labels and cannot name an obvious difference. If the copy cannot pass after the second reader's change, say so in the tool and in the post.

5. **Take one item through every view** on the sheet.
   *Gate:* one script walks every view with a real mouse, at 1440 and at 390 px. Views 1 to 3 need no search: they are the first screen. Each other view is one labeled step away, and the sign for it is on the first screen.

6. **Fill the set.** A first show needs breadth: 48 items worked twice. If his brief gives a count, that count ships. Choose by eye from at least four times as many.
   *Gate:* a contact sheet, drawn by the tool's own renderer, where no two items look the same at 100 px. Look at each one at its largest size, and several repeats wide if it repeats. A pair sheet for copies, with the known differences by number. No copy is dropped or held back before the [second reader](references/copy-review.md) has looked at it and its change was tried.

7. **Run `10x` on each view by itself,** the small ones too, with type scale and grouping. "The draw one UI needs a 10x. Looks like a child made it." Then run the sweep. Then one stranger pass by Opus and one by Astra, at the same time, each blind to the other, on a desktop size and a phone size. Where they agree, do it.
   *Gate:* every row of [the sweep](#the-sweep) passes.

8. **Show it.** Send the running address, the contact sheet and the known differences. Keep the address alive while he plays, and say when a reload is needed. Then follow [his notes](#his-notes).
   *Gate:* no open note.

9. **Release,** after his go. See [Release](#release).

10. **Make the video** with `reply-video`, from the release build on this Mac. It can come before his go when the brief asks for it. Nothing is published before the go. It needs the strip from step 3, the claims and the best pictures.

## The nine views

All three tools grew toward these, and he asked for most of them one at a time. Plan them at the start. Each is small. A view can be a state of the main surface, and it does not need its own page.

| View | What it gives | Snow Studies | Pattern studies |
| --- | --- | --- | --- |
| **1. Alive** | One perfect item, in motion at once, then the rest | One crystal grows, then the view pulls back to the snow | A full-window sheet that moves once by itself |
| **2. Touch** | The one gesture | Click the ice, choose an ending | Pull the sheet |
| **3. More from here** | 3 or 4 others that share this one's base, and again from any of them | Four endings, "more like this" | Shuffle, and palettes on this sheet |
| **4. Wander** | A place with no edge, where new ones keep coming | The snowfall | A drag that never jumps |
| **5. All of them** | The set in the main view, in one look, so that only the thing itself differs | Gallery | Pattern book |
| **6. Your own** | Start from ready parts or a rough mark. The tool meets you halfway | Draw an arm, see the nearest crystals | Drag in a flower |
| **7. How it is made** | The rule, to see and play with, on its own page. Pictures have a legend, 3 or 4 short labels, and the end state named | Grids of grown crystals | Layers that lift apart |
| **8. The real thing** | The source beside ours, with credit | Bentley's photos | The original paper |
| **9. Take it** | A file for a real use, and a link that restores exactly this | Picture, cut file, film, link | Repeat, SVG, one plate for each ink |

Views 1, 2 and 3 are the tool. If time is short, make those three perfect and leave others out.

## The design rules

**The work**

- It fills the screen, in the center of the space that the controls leave. No black stage by default.
- Explanation never lies on the work.
- Each mark means something in the subject. If you cannot say what a line is, remove it.
- **A look control changes the look only.** The structure stays the same, and a pixel count proves it. A control that carries the subject's rule (from drawn to ornament) is not a look control.
- A person can go closer: pan, zoom, and a stop at "the whole thing" before the view leaves it. Lines stay sharp and still.
- If the content repeats, the gesture repeats, on both axes, with no jump.
- What a person makes is drawn in the subject's material from the first stroke. A drawn line shows as ice, not as a line.

**Choices**

- **Each choice is a picture of its result**, made by the real renderer from the current item, and clear at rest at the size that it has. A word such as "fern" is a label under it, never the choice.
- **Show all the values at once, not a slider and one result.** Use a row, or a grid with two axes. Put a plain word and an arrow on each axis ("warmer", "more water"), time (if there is time) to the right, and the number in small text. Mark "now" with a line, not with another picture.
- A live slider is right when the change itself is the delight and the hand feels it. Two useful states make a switch.
- The choice appears where the person touched. It is small, it has a title, and it does not cover the part that it changes.

**Controls**

- One narrow column on the left, one card, groups made by space. All choices for the work are on one side of it. Controls that are an object from the subject's world (the printed label on a pattern sheet) are the other good answer.
- Four or five likely controls first, in the order of [what people do](references/audience.md): the look, another one, the hand on the work, all of them. The rest is one step away.
- Two levels at most: a simple one and a slightly richer one. They drive the same thing, they convert both ways, and **only the person changes the level**.
- Controls that act on an open item show only when one is open.
- One control, one job. Everything that changes one thing is in one place. "Start new" and "edit this" are two doors.
- Control text has one fixed color. The user's palette appears only as accents.
- A change of layout moves the same work smoothly. To hide the controls is its own control.
- Names appear on hover, with no shift. On a touch screen they stand under the icon. If a control needs a help sentence, change the control, then remove the sentence. A hint hides during use. It can come back when the pointer enters the work, and it stops once the person knows.

**State**

- What he picked stays: across items, views and a reload. Undo works in every view.
- Back out of a thing to the place that you came from.
- The link holds exactly what is on the screen.

## The sweep

Run each row on every item, not on a sample. For a generator with no end: every preset, layout and palette, on 20 fixed seeds. Report the worst case with a picture.

| Row | Check |
| --- | --- |
| Phone | WebKit at 390 × 664 and 375 × 548: the work has 60% of the first screen, and the touch works with a tap. [The rest](references/audience.md#what-that-means) |
| Choices | Cover every label. Can you still tell the options apart? Open each small picture: what opens is the same thing |
| Speed | At 2560 × 1300, density 2: 55 frames a second while things move. A press answers in 100 ms, with something of the subject if the result takes longer |
| Contrast | Control text, marks, small pictures and loose layers, on every item in every palette |
| Gesture | Drag, scroll and turn past two full cycles, on both axes. Click while it still moves |
| Editing | If the tool has an editor, on three items: pick a part, move it, undo it. The part has a name, and no hole stays |
| State | Change the look and the level, go to the next item and back, reload, open the link in a clean browser. Nothing changed by itself |
| Layout | 2,560 px, 1,440 and 390. The work is centered, and nothing is shown twice. Byron reviews on a large monitor |
| Words | Delete each sentence. Is the control still clear? Plain words for a person who does not know the subject |
| Claims | Each date, count and "traced from" agrees with the source sheet |
| Export | Open each file in a program that reads it, or say that you did not |
| Events | `node tools/events.mjs <name>`: one page view, one line for each act in the steps, and no line that nobody caused |

## His notes

- Take them as they come. Finish the piece in hand, keep one list in the task file, and answer all of it in one report.
- **Find the cause before the fix.** Notes about faint previews, missing labels and "what is fern" are one note: a choice must be a picture. Fix it everywhere, and look for the next place where he would say it.
- **A note about a look gets pictures first.** Render three or four stills with letters, send one sheet, and build the one that he picks. "Perfect" ice took 8 messages without this.
- **A note that adds something:** add the smallest version, and say what it replaces. Notes on the work, modes and sliders came in this way and went out again.
- He often puts the answer in the same message as the complaint ("some sort of popover that appears on click where you can choose"). Build that first, not your own variant.
- Close each note on **all** items and views, and run the layout check again. Several of his notes were about something added to answer an earlier one.
- When he asks for a thing that exists, the sign is at fault, not he.
- For a large set, put Keep and Drop buttons in the local version. He ranked 31 displays that way, and he does not answer a question about numbers in chat.

## Release

One PR in the portfolio repository holds the tool, its card and its post (`portfolio-content`, and `tools/README.md` there).

- The address is short: `byroni.us/<word>`.
- **The first visit, the link picture and the video show the same item in the same default look.** One item, large, reads at phone size.
- The events check passes. See [Say what people do](#say-what-people-do).
- The page links to its article and to the sibling tools. The goal is that people find the rest of Byron's work.
- Test every claim of the post in the release build, and make step 6's sheet again from it. State the limits.
- The article tells how it was made, in the order that it happened, with real pictures from along the way, the failures included. So **save a picture at each stage.** A separate session can write it while you make the video. It goes live before the reply on X, because the reply links to it.
- Ask Byron to open the page on his iPhone from a link in the X app before the post. No tool here can do that.

## Say what people do

Each tool reports how it is used from its first release, so that the next version is built on facts. The first release of Pattern studies did not, and nobody could say whether a person had saved a file. Build this in step 5, with the views. The rules, the kinds and the names are in `tools/README.md` of the portfolio, under "Say what people do". Follow them, do not invent others.

1. Put `data-tool="<name>"` on the `/ga.js` script tag. Without it, each address change counts as a page view.
2. Call `track(kind, action, item?)` from `tools/track.ts` in the few places where state changes: the undo step, the function that opens a view, the function that saves a file.
3. Cover these at least: the touch, each view, more from here, undo and reset, each save by its kind, a copied link, and each failure.
4. One gesture is one event. Hints, animations, restored links and Back send nothing. Send only names that the tool owns, never what a person typed, loaded or drew.
5. Write the steps in `tools/<name>/tools/events.mjs` and run the check. It uses the real Analytics script and stops every hit, so it adds no false visits.

A week after the release, read the events and compare them with what you expected (`site-metrics`).

## What to build with

Start in `tools/<name>` of `~/Projects/wall-portfolio`, in a worktree, not in a new folder in `~/Projects`. Keep videos and contact sheets out of git.

A static tool: Vite, SolidJS and TypeScript, pnpm. Read the nearest tool first. `pattern-studies` has inks, tracing, plates and the editor. `snow-studies` has a GPU simulation, a field with no edge, pan and zoom, exact links, grids, and the walk, speed and sameness scripts. `color-studies` has pictures as input and the ranking buttons. Use `scaffold-solidstart-tsx` only when the tool needs a server.

- Use one renderer for the tool, the small pictures, the sheets, the pairs and the saved files.
- Write the walk script with the first view, and add to it. Write the speed script before the second view.
- Independent parts (the science, a search, the speed) go to subagents. One session owns the main view.
- The images that you read fill the context. Join them into one sheet before you look.

Cases: [Snow Studies](references/snow-studies.md), with notes for GPU tools, and [Pattern studies](references/pattern-studies.md).
