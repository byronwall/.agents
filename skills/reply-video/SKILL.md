---
name: reply-video
description: "Make a short, tightly cut product video for a quote post on X: take the input or job from someone else's post, do it in one of Byron's tools, and show the better result. Standard theme, cover thumbnail, captions and end card. Use for `/reply-video`, \"make a video like the Mermaid one\", \"show my tool doing this\", \"quote tweet this with a video\", \"marketing video\", \"launch clip\", or a product demo video for X. Not for faux product UI (`stageshow`) or a written post (`prompt-test-post`)."
---

# Reply video

Someone posts a tool or a demo. Byron quotes it with a video of his tool on **the same input**, with a better result. The quoted post shows their version, so the video shows only ours.

The goal: a stranger thinks "this is an amazing tool, let me click and explore", and likes and reposts it at once. The cover earns the first look, the first five seconds earn the rest, and the end card earns the click.

**A hand touches the thing in the first shot, and the best result is complete by about 5 seconds.** Most viewers are on a phone, do not know Byron, and more than half leave before then ([the numbers](../post-to-tool/references/audience.md)). The first final cut of Snow Studies was pretty for 6.6 s before anybody clicked, and it had to be made again.

Look at [the Mermaid example](examples/mermaid/) and its [sheet.png](examples/mermaid/sheet.png) before you start, for the craft. Its order is old: the first touch comes at 6.7 s. For a creative tool, look at [the Snow Studies shot list](/Users/byronwall/Projects/planning/tasks/TASK-0317/video/video.mjs). If the tool does not exist yet, build it with `post-to-tool` first.

The craft is rarely what fails. The story is, and it is cheap to correct before the capture and expensive after. So the story goes on one image, two readers attack it, and Byron sees it, before any motion is captured.

## The standard

Do not design a new look for each video. The kit draws all of this:

- 1440 × 1080 (4:3, tall in the feed), 60 fps, no sound. Captions carry the story, because X plays videos muted.
- **One header on every frame,** cover and end card included: logo, name and URL in a small bar at the top.
- **One caption bar below it,** in the product's accent color. The caption is the largest text on the frame, so it leads. All text is Schibsted Grotesk, and the caption is medium weight, left-aligned. The `art` look below is the exception. Both bars are at the top because X's controls (seek bar, pause, time, sound) cover the bottom 17% on hover or tap. That is 72 of 425 px on x.com, measured on the Mermaid post, where they hid the captions. The controls have a fixed size, so a narrow player loses more.
- **Cover (0.6 s).** The claim in the caption bar, and one or two crops of the finished result. It is the first frame, so X uses it as the thumbnail.
- **Shots.** Real captures of the release build. The camera glides to a new framing in 0.6 s, and each change of state fades in 0.3 s, so a viewer always knows where they are. Only the cover, the end card, a move to a different page, and a fast run of finished items on one center are cuts.
- **End card (2 s).** Logo, a very large URL, and one line that removes the last doubt ("No sign-in").

Change the theme in `kit/stage.html`, for all videos, and only when Byron asks.

**`art: true`** in a shot list is the one other look. Use it when the picture is the product (Pattern studies). One slim paper strip holds the caption in Libre Bodoni and the URL, captions change on the cut, the cover panels fill the frame, and `end: { line, img }` puts the URL over a picture. Capture its pages at 1280 × 836 and `scale: 1.5`. Limits: 1270 px for the claim and 980 px for a caption.

## Steps

Do not start a step before the gate of the last one passes.

**A size, length or shot list in Byron's brief wins** over this skill. The kit draws 1440 × 1080 only. If the brief asks for another size, say so on the story sheet, and say what you would do: change the kit, or use the standard size. In a short cut, the cover and the end card still take about 2.5 s.

**With no quoted post,** use the tool's default item as the input. Skip the checks that name the quoted post, and the reply.

1. **Freeze the product.** Read the post: its exact input, its best moment, and what its readers want next. If it shows no input to copy, use the tool's default example, and tell Byron. Do the job by hand in the release build, with their input. If the result is ugly, change the action (a shorter drag, another option), not the capture. If ours is not better at this job, stop and tell Byron: a weak comparison does harm.
   *Gate:* a list of the claims that the video can make, each with its evidence. "All layouts" was false for the Mermaid video, and "one line changed" was true. For a copy of a source, the evidence is the two side by side. After this, product changes stop.
2. **Write the brief,** in `story.md`:
   - the feeling a viewer should have, in one sentence
   - what the quoted post shows
   - the three best pictures in the product, and the thing that a viewer cannot guess (how many, how deep)
   - **the touch:** what a hand does, and what comes of it, in the first 3 seconds
   - the payoff: the one moment that must move, complete by about 5 s
   - the one object that goes through the first half. What the viewer sees made is what the next shot changes
   - the claim for the cover, in eight words or less, and the first line of the post

   *Gate:* the claim says why to care, not how the tool works ("Make a pattern, or play with a classic", not "One flower fills the sheet"). It invites the viewer to do it: "Grow your own snowflake" beat "No two alike. Make yours." The claim and the post say the same thing.
3. **Make the story sheet.** Take one `shot()` for each shot. Write the whole shot list, then run `--sheet`. For motion that is not captured yet, give the shot `stills: ['drag-0', 'drag-4']` beside `frames`.
   *Gate:* [the story checks](#the-story-checks) pass.
4. **Review the story.** Run pass A of [the review](references/review.md): a fresh Opus subagent and Astra, at the same time. Correct the sheet. Then send Byron the sheet, the claim, the post text and a table of what the reviewers said and what you refused. Ask one question: is this the story? Continue without an answer. His correction is still cheap here.
5. **Capture the motion:** the action and the payoff first, with `kit/capture.mjs`.
   *Gate:* every sequence is complete in `geo.json`.
6. **Cut.** Run `--sheet`, look inside each transition with `--at`, then render.
   *Gate:* no `FIX:` line. Each `LOOK:` line is corrected, or you can say why it stays.
7. **Check the render.** Run pass B of the review with one fresh reader. Stop after it.
   *Gate:* the must-fix list is empty.
8. **Write the post, the reply and the page title together** with `write-byron-voice` (`references/x-posts.md`). The reply goes under the original post that Byron quoted, never under his own post. It carries something that gets noticed there: a picture that fits their subject, and a link to the blog article, or to the exact page when there is no article. Names and numbers agree in all three and in the video. The post ends with the link to the page where a reader can do the same thing now, not the home page.
9. **Hand it over.** See the last section.

Put the work in the task folder: `story.md`, `capture.mjs`, `video.mjs`, the input, the MP4 and the cover. Captures go to `~/Projects/planning/tmp/tasks/TASK-NNNN/<run>/`. Delete them after Byron posts; the script makes them again.

## The story

For a tool that takes an input (a diagram, a data file):

| Shot | Ends by | Job |
| --- | --- | --- |
| Cover | 0.6 s | The finished result and the claim |
| Their input becomes ours | 2.5 s | A reader of the quoted post recognizes it, and it changes. Spend the one special effect here |
| The action | 5 s | One thing you do that theirs cannot. The pointer is already on its way when the shot starts |
| The proof | 7 s | What the action left behind |
| The whole screen | 9 s | It is a real product |
| One more turn | 14 s | Optional: a second action that is larger than the first |
| End card | + 2 s | URL |

For a tool where the picture is the product (`art`), this is the cut of Snow Studies that was posted, 18.9 s:

| Shot | Ends by | Snow Studies |
| --- | --- | --- |
| Cover | 0.6 s | One crystal, full frame. "Grow your own snowflake" |
| **Touch** | 2.2 s | The pointer clicks **the cover's crystal**. The outside melts, and a choice is made |
| **Answer** | 3.5 s | It grows a new way, full size |
| **Payoff** | 6 s | "Same start. Four endings." All four are full at 5.3 s |
| Many | 8.5 s | "No two alike": one growth, 13 crystals, each cut on the same center |
| Closer | 10 s | "Look closer" |
| Make your own | 17 s | "Or draw your own", the nearest match, open it, watch it grow |
| End card | + 1.8 s | The URL over the best picture. "Free. No sign-in." |

Put the source beside ours after the payoff, and only when the two can stand a hard look. The Bentley pairs could not, so they went into the article.


- Aim for 12 to 18 seconds. The renderer refuses more than 20.
- One idea for each shot and one caption for each idea. Two to six words, about 34 characters at most, in plain verbs: "Drag a box. The lines follow."
- The picture moves within the first second. Start inside an action, or give the first shot a slow push (`from`). Three of the first four videos were still for 2 seconds, and the fourth moved only the pointer.
- The first shot after the cover is as full as the cover. Never cut from a rich cover to an empty page, a form or a file picker, even if a user starts there.
- The payoff has frames. A cut to the finished result loses the event.
- **Keep one object.** Do not replace the thing that was just made with another one. Each action leads to a result that stays on the screen long enough to enjoy.
- No shot repeats the demo of another shot. The same trick a second time, before the payoff, is where viewers leave.
- Use the tool's default look from start to end. It is the look of the link picture and of the first visit too. Byron turned down a black cut of Snow Studies that a reviewer preferred.
- Show the work, not the panel. Crop the sidebar out of an action shot. A menu that cannot be read at 360 px is there for a moment, or not at all.
- Motion is the subject's own: it grows, melts, lifts or repeats. A camera move over a still picture is the second choice. When the caption says "it grows", show growth.
- Cut anything a viewer waits for: loading, pointer travel, typing, menus. A shot starts just before its event and ends when its caption has been read.
- Name no other product in a negative way in the video. The comparison is in the post.
- The cover never shows someone else's tool.

### The story checks

- The first shot after the cover shows what the quoted post shows.
- The three best pictures are in the first half.
- Cover everything after 5 s. What is left still says what the tool is and why to want it.
- The link opens on the item of the cover, and one tap there does what the first shot did.
- The video does everything that the claim says.
- The sheet shows the first and the last frame of each shot. Look at how each shot **starts**.
- The feed image alone tells the story: whose tool, what goes in, what comes out.
- Read the captions alone, in order. They tell the story with no pictures.
- Every shot that Byron asked for is there.

## Framing

Decide this before the shot list. Ask: **where does the effect of the action show?**

| The effect shows | Framing |
| --- | --- |
| In the thing you touch, or in one place beside it (draftably: a box, then its line of text) | Go close for the action and wide for context. When an edit of the text moves the picture, show both in one frame: pan the product beside the text off camera. |
| In several places at once (explorEDA: a drag in one chart filters the others) | Keep one framing that holds the cause and every effect. Do not zoom in. The change across the screen is the subject. |

- For the second kind, make the product fit the frame, not the camera. Use a smaller page (960 wide gives readable chart text), fewer panels, shorter rows, and remove what the story does not use. Four charts in a 2 × 2 grid read well.
- Point at one part with `marks: [{ box, outline: true }]`. The rest stays on screen.
- Keep each thing in one place from shot to shot. Set up the layout off camera if a panel would jump, as in [the explorEDA capture](/Users/byronwall/Projects/planning/tasks/TASK-0307/exploreda/capture.mjs).

## The kit

Run from the task folder. `K=~/.agents/skills/reply-video/kit`.

```bash
node capture.mjs <captures>                         # photographs the states
node $K/render.mjs video.mjs <captures> --sheet     # cover, end card, first and last frame of each shot, and the cover at feed size
node $K/render.mjs video.mjs <captures> --review    # the evidence for a reviewer, in <captures>/review
node $K/render.mjs video.mjs <captures> --at 2.2,2.4,2.6   # look inside a move
node $K/render.mjs video.mjs <captures>             # video.mp4 and video-cover.png: 15 seconds, or a minute for full-frame art
```

`render.mjs` prints a `FIX:` line, and makes no video, when a caption is too wide or too short to read, a view or a cover crop is enlarged until it blurs, frames run past their shot, the accent is too light for white text, or the video is too long. It prints a `LOOK:` line when nothing moves in the first second, the picture stands still for more than 1.5 s, the first touch comes after 1.8 s, or the shot with `payoff: true` is complete after 5.5 s. If the MP4 is over 10 MB, it also writes `video-x.mp4`, because an upload through Claude in Chrome stops at 10 MB.

### Capture

Copy [examples/mermaid/capture.mjs](examples/mermaid/capture.mjs). In a task folder, change its import to ``const { start } = await import(`${homedir()}/.agents/skills/reply-video/kit/capture.mjs`)``, with `homedir` from `node:os`. `start(url, out, options)` opens the page at 1280 × 752, which fills the product area at full width, three times sharp. If the product needs more room, such as a dashboard, set `size` to the smallest page that shows the result, up to about 1640 wide. The closest view is `1440 / scale` page pixels wide.

A WebGL or canvas page can time out at three times. Use `scale: 1.5` with views of 960 px or more, and `args: ['--use-angle=metal', '--enable-gpu']`. Capture one short sequence first and time it: a full run of more than about 3 minutes means that the scale is too high.

`add: true` keeps the captures of an earlier run in the same folder, so you can take one shot again.

It gives you:

- `page`: the Playwright page, for everything else.
- `shot(name)`: one still state.
- `rect(name, selector)` and `lines(name, selector)`: places on the page, saved in `geo.json`. Take views, crops and marks from them when you can.
- `drag(name, from, to, n, { check, stills })`: one image for each step, with the pointer path. The motion is smooth because it is not a recording. A list of points in `to` makes one long path. `check(i)` measures a claim on each frame. `stills` saves five images for the story sheet.
- `type(name, text)`: one image for each letter.
- `seq(name, n, step)`: one image after each `step(i)`, for any other motion: a zoom, a scroll, a slider. For the product's own CSS animation, pause `document.getAnimations()` and set `currentTime` for each step.
- For a page that animates by itself (a simulation, falling snow), stop the clock and step it: `page.clock.install()`, then `page.clock.runFor(33)` in each `seq` step. [The Snow Studies capture](/Users/byronwall/Projects/planning/tasks/TASK-0317/video/capture.mjs) does this, with one named part for each shot, so you can take one shot again.
- `hold()` and `release()`: stop the page's short timers, to photograph a state that the page skips past.
- `done()`: closes the browser. `geo.json` is saved after each step, so a run that fails late still renders.

Use a demo or synthetic data. Never capture private notes, work material or a signed-in account.

### Shot list

`video.mjs` exports a function of `geo.json`. All places are in page pixels.

```js
export default g => ({
  brand: 'draftably',                       // a row in kit/brands/brands.json
  cover: { claim: 'Paste Mermaid. Get this.', panels: [{ img: 'rest', crop: [16, 178, 546, 480] }] },   // [x, y, w, h], one or two panels
  shots: [
    { d: 1.5, img: 'paste', view: [0, 134, 610], cap: 'Paste Mermaid', key: '⌘ V' },     // view: [x, y, width]
    { d: 2.3, frames: 'drag', view: { on: g.rects.diagram }, at: .3, play: 1.3, cap: 'Drag a box. The lines follow.' },
    { d: 1.9, img: 'all', click: { on: g.rects.bar, at: .6 }, after: 'filtered', cap: 'Click a bar. Every chart filters.' },
    { d: 1.9, img: 'rest', marks: [{ box: [60, 460, 460, 100], label: 'saved' }], cap: 'The move is saved as text' },
  ],
  end: { line: 'Paste your own. No sign-in.' },
});
```

- A shot with no `view` keeps the last one, and its change fades in. A new `view` makes the camera glide. `move` sets the glide in seconds, `from: view` starts the camera there and moves it for the whole shot, and `cut: true` makes a hard cut, for a different page only.
- Put `payoff: true` on the one shot that holds the payoff. The renderer prints when it is complete, and when the first touch comes.
- A shot with no `cap` keeps the last caption.
- `click` brings the pointer to a rect and presses. `after` is the image from that moment. After `frames`, it is the state when the drag ends. Photograph both states and save the rect in `capture.mjs`.
- `cursor: [[seconds, x, y], …]` sets another pointer path. A drag moves the pointer itself. The pointer goes on from where the last shot left it. `cursor: false` hides it.
- `morph` slides matching words from one text capture to the next. Use it when the change is a conversion. The Mermaid example shows how.

### A new product

Add its logo to `kit/brands/` and a row to `brands.json`: name, short URL, accent. Take the logo and the accent from the product's repository. White text must be readable on the accent.

## Check the frames

Read every frame of the sheet at full size, and the feed image at its own size.

- No word, box or line number is cut at the edge of a cover panel. This was the most common fault.
- The subject of each caption is on screen, large, and above the dashed red line. X's controls cover what is below it. The line is only on the sheet.
- The cause and all of its effects are in the same frame.
- No error text, tooltip, half-typed word or cookie banner.
- If two covers are close, render both at phone size and compare the pictures.

Use `--at` in the middle of every transition, morph, drag start and drag end. No panel jumps to a new place, no text crosses other text, and no "before" state already holds the result.

## Hand over

1. Give an honest verdict with the video: post it, or not yet, and the weakest part. A correct tutorial is not a reason to post.
2. Copy the MP4 (`video-x.mp4` when there is one) to `~/Projects/planning/reference/x-outbox/assets/<slug>/`. Write the post file in `reference/x-outbox/review/`, with the format in `reference/x-outbox/README.md`, `status: review`, `quote_url` and the reply text.
3. Tell Byron what is an edit and not the product's own speed, such as a held state or a word morph. Tell him which claims you left out and why.
4. When he asks, open the quote composer in Chrome, add the text and the video, and stop. **Byron clicks Post.** Check that the composer shows the cover.
5. When he sends the link, move the post file to `posted/`, and record the link in the task.

A longer cut (up to 60 seconds) is only for a reply to a question or a landing page. Make it a second shot list with `max: 60`, and only when Byron asks.
