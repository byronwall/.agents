---
name: reply-video
description: "Make a short, tightly cut product video for a quote post on X: take the input or job from someone else's post, do it in one of Byron's tools, and show the better result. Standard theme, cover thumbnail, captions and end card. Use for `/reply-video`, \"make a video like the Mermaid one\", \"show my tool doing this\", \"quote tweet this with a video\", \"marketing video\", \"launch clip\", or a product demo video for X. Not for faux product UI (`stageshow`) or a written post (`prompt-test-post`)."
---

# Reply video

Someone posts a tool or a demo. Byron quotes it with a video of his tool on **the same input**, with a better result. The quoted post shows their version, so the video shows only ours.

The goal is a click: on the video, or on the link. The cover earns the first click and the end card earns the second.

The first one was [the Mermaid quote post](https://x.com/byronwall/status/2138095858151518657). [examples/mermaid/](examples/mermaid/) is that story in the standard theme: look at [sheet.png](examples/mermaid/sheet.png) before you start.

## The standard

Do not design a new look for each video. The kit draws all of this:

- 1440 × 1080 (4:3, tall in the feed), 60 fps, no sound. Captions carry the story, because X plays videos muted.
- **One header on every frame,** cover and end card included: logo, name and URL in a small bar at the top.
- **One caption bar below it,** in the product's accent color. The caption is the largest text on the frame, so it leads. All text is Schibsted Grotesk, and the caption is medium weight, left-aligned. Byron rejected a serif here, except in the `art` look below. Both bars are at the top because X's controls (seek bar, pause, time, sound) cover the bottom 17% on hover or tap. That is 72 of 425 px on x.com, measured on the Mermaid post, where they hid the captions. The controls have a fixed size, so a narrow player loses more.
- **Cover (0.6 s).** The claim in the caption bar, and one or two crops of the finished result. It is the first frame, so X uses it as the thumbnail.
- **Shots.** Real captures of the live product. The camera glides to a new framing in 0.6 s, and each change of state fades in 0.3 s, so a viewer always knows where they are. Only the cover, the end card and a move to a different page are cuts.
- **End card (2 s).** Logo, a very large URL, and one line that removes the last doubt ("No sign-in").

Change the theme in `kit/stage.html`, for all videos, and only when Byron asks.

**`art: true`** in a shot list is the one other look, for a product whose picture is the point (Pattern studies). One slim paper strip holds the caption in Libre Bodoni and the URL, captions change on the cut, the cover panels fill the frame, and `end: { line, img }` puts the URL over a picture. Capture its pages at 1280 × 836. Limits: 1270 px for the claim and 980 px for a caption. Two reviewers said the standard bars took too much of the frame there.

## Steps

1. **Read the post.** Get its exact input, its best moment, and what its readers will want next. If the post shows no input to copy, use the tool's own default example, and tell Byron.
2. **Find the one claim.** Say it in six words or less: "Paste Mermaid. Get this." It is the cover. Then choose at most three things that ours does and theirs does not. If ours is not better at this job, stop and tell Byron: a weak comparison does harm.
3. **Do the job by hand first,** on the live product, with their input. Look for the ugly result now. If the result is ugly, change the action (a shorter drag, a different option), not the capture. Test each claim a caption will make, and write only what holds. "All layouts" was false for the Mermaid video, and "one line changed" was true.
4. **Write the shot list** with captions before any capture. See the shape below.
5. **Capture** the live product with `kit/capture.mjs`.
6. **Render the sheet,** correct it, then render the video.
7. **Write the post** with `write-byron-voice` (`references/x-posts.md`). End it with the link to the page where a reader can do the same thing now, not the home page.
8. **Hand it over.** See the last section.

Put the work in the task folder: `capture.mjs`, `video.mjs`, the input, the MP4 and the cover. Captures go to `~/Projects/planning/tmp/tasks/TASK-NNNN/<run>/`. Delete them after Byron posts; the script makes them again.

## The story

| Shot | Seconds | Job |
| --- | --- | --- |
| Cover | 0.6 | The finished result and the claim |
| Their input | 1.5 | A reader of the quoted post recognizes it |
| The change | 2 to 2.5 | The moment it becomes ours. Spend the one special effect here |
| The whole screen | 1.5 | It is a real product |
| The action | 2 to 2.5 | One thing you do that theirs cannot |
| The proof | 2 | What the action left behind |
| One more turn | 3 to 5 | Optional: a second action that is larger than the first |
| End card | 2 | URL |

- Aim for 12 to 18 seconds. The renderer refuses more than 20.
- One idea for each shot and one caption for each idea. Two to six words, about 34 characters at most, in plain verbs: "Drag a box. The lines follow."
- Cut anything a viewer waits for: loading, pointer travel, typing, menus. A shot starts just before its event and ends when its caption has been read.
- Name no other product in a negative way in the video. The comparison is in the post.
- The cover never shows someone else's tool.

## Framing

Decide this before the shot list. Ask: **where does the effect of the action show?**

| The effect shows | Framing |
| --- | --- |
| In the thing you touch, or in one place beside it (draftably: a box, then its line of text) | Go close for the action and wide for context. |
| In several places at once (explorEDA: a drag in one chart filters the others) | Keep one framing that holds the cause and every effect. Do not zoom in. The change across the screen is the subject. |

- For the second kind, make the product fit the frame, not the camera. Use a smaller page (960 wide gives readable chart text), fewer panels, shorter rows, and remove what the story does not use. Four charts in a 2 × 2 grid read well.
- Point at one part with `marks: [{ box, outline: true }]`. The rest stays on screen.
- Keep each thing in one place from shot to shot. Set up the layout off camera if a panel would jump. In [the explorEDA capture](/Users/byronwall/Projects/planning/tasks/TASK-0307/exploreda/capture.mjs), the first chart stays still while the others arrive.
- Byron rejected a first explorEDA cut that showed one chart at a time: a viewer could not see the charts change together.

## The kit

Run from the task folder. `K=~/.agents/skills/reply-video/kit`.

```bash
node capture.mjs <captures>                         # photographs the states
node $K/render.mjs video.mjs <captures> --sheet     # the last frame of each shot, and the cover at feed size
node $K/render.mjs video.mjs <captures> --at 2.2,2.4,2.6   # look inside a move
node $K/render.mjs video.mjs <captures>             # video.mp4 and video-cover.png, about 15 seconds
```

`render.mjs` prints a `FIX:` line, and makes no video, when a caption is too wide or too short to read, a view or a cover crop is enlarged until it blurs, frames run past their shot, the accent is too light for white text, or the video is too long.

### Capture

Copy [examples/mermaid/capture.mjs](examples/mermaid/capture.mjs). In a task folder, change its import to ``const { start } = await import(`${homedir()}/.agents/skills/reply-video/kit/capture.mjs`)``, with `homedir` from `node:os`. `start(url, out, options)` opens the page at 1280 × 752, which fills the product area at full width, three times sharp. If the product needs more room, such as a dashboard, set `size` to the smallest page that shows the result, up to about 1640 wide. The closest view is 37% of the page width, so a larger page means smaller text on a phone. It gives you:

- `page`: the Playwright page, for everything else.
- `shot(name)`: one still state.
- `rect(name, selector)` and `lines(name, selector)`: places on the page, saved in `geo.json`. Take views, crops and marks from them when you can.
- `drag(name, from, to)`: one image for each step, with the pointer path. The motion is smooth because it is not a recording.
- `type(name, text)`: one image for each letter.
- `hold()` and `release()`: stop the page's short timers, to photograph a state that the page skips past.
- `done()`: writes `geo.json`. Without it, nothing renders.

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

- A shot with no `view` keeps the last one, and its change fades in. A new `view` makes the camera glide. `move` sets the glide in seconds, and `cut: true` makes a hard cut, for a different page only.
- A shot with no `cap` keeps the last caption.
- `click` brings the pointer to a rect and presses. `after` is the image from that moment. After `frames`, it is the state when the drag ends. Photograph both states and save the rect in `capture.mjs`.
- `cursor: [[seconds, x, y], …]` sets another pointer path. A drag moves the pointer itself. The pointer goes on from where the last shot left it. `cursor: false` hides it.
- `morph` slides matching words from one text capture to the next. Use it when the change is a conversion. The Mermaid example shows how.

### A new product

Add its logo to `kit/brands/` and a row to `brands.json`: name, short URL, accent. Take the logo and the accent from the product's repository. White text must be readable on the accent.

## Check the sheet

Read every frame at full size, and the feed image at its own size.

- The feed image alone tells the story: whose tool, what goes in, what comes out.
- No word, box or line number is cut at the edge of a cover panel. This was the most common fault.
- The subject of each caption is on screen, large, and above the dashed red line. X's controls cover what is below it. The line is only on the sheet.
- No error text, tooltip, half-typed word or cookie banner.
- Read the captions alone, in order. They tell the story with no pictures.

- The cause and all of its effects are in the same frame.

Use `--at` in the middle of every transition, morph, drag start and drag end. No panel jumps to a new place, and no "before" state already holds the result. Then send the MP4 to Byron.

## Hand over

1. Copy the MP4 to `~/Projects/planning/reference/x-outbox/assets/<slug>/`. Write the post file in `reference/x-outbox/review/`, with the format in `reference/x-outbox/README.md`, `status: review` and `quote_url`.
2. Tell Byron what is an edit and not the product's own speed, such as a held state or a word morph. Tell him which claims you left out and why.
3. When he asks, open the quote composer in Chrome, add the text and the video, and stop. **Byron clicks Post.** Check that the composer shows the cover.
4. When he sends the link, move the post file to `posted/`, and record the link in the task.

A longer cut (up to 60 seconds) is only for a reply to a question or a landing page. Make it a second shot list with `max: 60`, and only when Byron asks.
