---
name: post-to-tool
description: "Turn a post, book, artwork or set of references into an interactive tool that a designer can use and would share, then release it: collect sources, prove one faithful copy, build one example through every view, fill the set, sweep it, show Byron. Use for `/post-to-tool`, \"read this tweet and build a tool for it\", \"make a tool like Pattern studies / color studies\", \"faithful reproductions and riffs\", \"more like art, less like software\", or a small creative tool made to post about. The video comes after, with `reply-video`. Not for a feature in an existing app (`prototype-run`) or a new style for one (`art-direction`)."
---

# Post to tool

Someone posts something beautiful. Byron wants a tool that lets people play with it, and then a video that brings them to it.

The first run was Pattern studies: one post to 48 patterns, a published tool, a blog post and a video in a day. He called the first version "AMAZING", then sent 22 requests. 14 of them were in a skill, in an earlier message or in the notes of the sibling tool. **This process removes those, so that his notes carry only taste and craft.** The request table is in [references/pattern-studies.md](references/pattern-studies.md).

## Steps

One thread, in this order. Each step has a gate that someone can run or see. Open a task first.

1. **Collect.** Read the post, its thread and related posts by the same person. Save every source to disk at full size, with its link, maker and date. Mark each one: may copy, or may only inspire. Copy only work that is in the public domain (in the US, published more than 95 years ago). Look at the notes of the nearest older tool (`color-studies`, `pattern-studies`, their tasks): what did Byron correct there?
   *Gate:* a source sheet with one numbered cell for each file on disk.

2. **Say the concept, then continue.** One message, four sentences: what fills the screen, what the controls are, what a person takes away and in which file, and who the user is. "Artful" is not a house style. Pattern studies puts a printed label on the work, and color studies has side panels. Say which this one needs, and why. Do not wait for an answer.
   *Gate:* the message is sent before interface code.

3. **Prove one source.** Do this when the request says faithful, exact, reproduce or copy.
   - Take the hardest typical source to a finished pair: the source beside what the tool really draws, at one scale.
   - Choose the method on this one: trace from the file, fit shapes to it, or draw. Do not draw from what you see on a screen. Hand-made originals become "rounder and more regular" that way.
   - Decide what a **part** is: a thing that a person can name, such as a flower or a leaf. A trace gives loose ink shapes, so group them now. If you do not, a move leaves a hole.

   *Gate:* a fresh subagent gets the two pictures without labels, and cannot name an obvious difference in shape or color. Then send Byron the pair and continue.

4. **Take one example through every view:** the first screen, all items, palettes, make your own, how it is made, the original beside the copy, export.
   *Gate:* one script walks every view with a real mouse. Each view has an icon on the first screen.

5. **Fill the set.** The copies, by the method from step 3. Then the riffs, by taste. A first show needs breadth: 48 items worked.
   *Gate:* a pair sheet of all copies and a contact sheet of all items. A score ranks the pairs, but the eye passes them. List the known differences by number. Look at each item several repeats wide, or at its largest size, where joins show.

6. **Run `10x`, then the sweep.** Both come before Byron sees it.
   *Gate:* every row of [the sweep](#the-sweep) passes.

7. **Show it.** Send the running tool, the pair sheet, the contact sheet and the list of known differences. Then take his notes as they come: finish the piece in hand, make one list, and answer all of it in one report.
   - Close each note on **all** items and views, not only on the one in his picture. Four of his notes were about something added to answer an earlier note.
   - For a large set, put Keep and Drop buttons in the local version. He does not answer a question about numbers in chat.

   *Gate:* no open note.

8. **Release,** after his go, with `portfolio-content`. Every claim in the post is tested in the release build ("You can edit any of the 48" was claimed, but one of them was a single part). State the limits.
   *Gate:* step 5's pair sheet is made again from the release build. The product stops changing here.

9. **Make the video** with `reply-video`. Its first step needs the claims, the pair and the best pictures from this work. Send them there.

## The design rules

These are the defaults that he had to ask for. `byron-ui-taste` holds the general rules, so load it before step 4. This list is only what a tool made from art adds.

- **The work fills the screen,** and the controls are an object from the same world. More like art, still fully functional.
- **Show each view as an icon on the first screen.** Its name appears on hover, with no shift. He asked for two features that existed, because he could not see them.
- **Control text has one fixed color.** The user's palette appears only as accents. This ended four rounds on contrast.
- **No black stage** behind the work by default.
- **Four or five likely controls first,** ranked for the named user. The rest is behind one step.
- **Everything that changes one thing is in one place.**
- **One control does one job.** A mode never hides the controls. Hiding them is its own control.
- **"Start new" and "edit this" are two doors.** Start new opens with ready parts to drag in, not with an empty canvas and a brush.
- **Show a choice as its real result:** the palettes are this item, drawn in each palette.
- **What he picked stays.** A palette survives a change of item and a reload. Undo works in every view.
- **If the content repeats, the gesture repeats.** Drag past two full cycles, on both axes, with no jump.
- **Teach by a hint, not a sentence.** A thing that moves looks as if it can. The hint goes away after it is seen. If a control needs a help sentence, change the control, then remove the sentence.
- **Center a set and cap its row** (five across in the pattern book). A caption is nearer to its own item than to the next one.
- **Show the original.** It is the best proof, and people want to see it.

## The sweep

Run each row on every item, not on a sample. Report the worst case with a picture.

| Row | Check |
| --- | --- |
| Contrast | Control text, marks and loose layers, on every item in every palette |
| Gesture | Drag, scroll and turn past two full cycles, on both axes |
| Editing | On three copies: pick a part, move it, undo it. The part has a name, and no hole stays |
| State | Change the palette, go to the next item and back, reload. Nothing is lost |
| Layout | 2,400 px or wider, 1,440 and 390. Byron reviews on a large monitor |
| Copy | Delete each help sentence. Is the control still clear? |
| Claims | Each date, count and "traced from" agrees with the source sheet |
| Export | Open each file in a program that reads it, or say that you did not |
| Events | `node tools/events.mjs <name>`: one page view, one line for each act in the steps, and no line that nobody caused |
| Speed | A click answers in 100 ms, and no control moves |

## Say what people do

Each tool reports how it is used from its first release, so that the next version is built on facts. The first release of Pattern studies did not, and nobody could say whether a person had saved a file. Build this in step 5, with the views. The rules, the kinds and the names are in `tools/README.md` of the portfolio, under "Say what people do". Follow them, do not invent others.

1. Put `data-tool="<name>"` on the `/ga.js` script tag. Without it, each address change counts as a page view.
2. Call `track(kind, action, item?)` from `tools/track.ts` in the few places where state changes: the undo step, the function that opens a view, the function that saves a file.
3. Cover these at least: the touch, each view, more from here, undo and reset, each save by its kind, a copied link, and each failure.
4. One gesture is one event. Hints, animations, restored links and Back send nothing. Send only names that the tool owns, never what a person typed, loaded or drew.
5. Write the steps in `tools/<name>/tools/events.mjs` and run the check. It uses the real Analytics script and stops every hit, so it adds no false visits.

A week after the release, read the events and compare them with what you expected (`site-metrics`).

## What to build with

Start in `tools/<name>` of `~/Projects/wall-portfolio`, in a worktree, not in a new folder in `~/Projects`. Its `tools/README.md` says how to add and publish a tool. Keep video files and contact sheets out of git.

A static tool: Vite, SolidJS and TypeScript, pnpm, built to one HTML file so that release is one command. `pattern-studies` is the model: its `vite.config.ts` has the one-file build, and `tools/trace/` finds the repeat in a photo, averages it, cuts out each ink and makes the pair sheet. Read those before you write your own. Use `scaffold-solidstart-tsx` only when the tool needs a server.

Use one renderer for the tool, the sheets and the pair, so that a sheet shows what a person gets.

The images that you read fill the context. Join them into one sheet before you look, and write the open requests to the task file as they arrive.
