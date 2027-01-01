# The video review

A fresh reader finds what the builder cannot see. In the first run, the builder wrote "I'll make the old papers the lead", then rendered a cut whose first old paper came at 10.7 s. Both reviewers named it at once. All 19 findings of that round could be made from the shot list and stills, so review **before** the capture.

| Pass | When | Who | Evidence | Job |
| --- | --- | --- | --- | --- |
| A | The story sheet exists, before motion is captured | A fresh Opus subagent and Astra, at the same time, each blind to the other | `--sheet`, `--review`, the shot list, a contact sheet of what else could be shown | Story, order, cover, look, words |
| B | After the render | One of them, fresh | `--review` again, and the MP4 | Faults, and whether the fixes landed |

Two passes, then stop. Run pass A again only if the story changes. If only one reader can run, use the Opus subagent.

## Evidence

`node $K/render.mjs video.mjs <captures> --review` writes `<captures>/review/`: `time-N.png` (a frame each half second), `joins-N.png` (each join at 10 frames a second), `phone.png` and `motion.txt`. Add a screenshot of the quoted post. In pass A, planned motion is not captured yet, so list it in the brief.

Astra, from the task folder:

```bash
codex exec -m gpt-6.3-astra -c model_reasoning_effort='"high"' -s workspace-write -i <image>,<image> -o review-astra.md "Read brief.md and do that review. The attached images are its evidence, in this order: … Give the review as your final message." < /dev/null > review-astra.log 2>&1
```

## The brief

Fill in the angle brackets. Keep the rest word for word.

```text
# Review a short video for X before it is posted

Be adversarial but supportive: try hard to find why this would be scrolled past, say what
truly works, and give fixes that could be made today. Do not be polite about weak parts.
Do not invent praise or statistics.

## What it is
<length, size, silent, whose tool, what the tool does: 3 sentences>
<the quoted post: who, what it shows, the screenshot>

## The goals, in his words
"I want the video to be immediately compelling for someone to think 'this is an amazing tool, let me click and explore'. I want them to like and repost my tweet immediately."
<1 to 3 more exact quotes from Byron, about this video>

## The viewer
On a phone, does not follow him, sound off. On the last video of this kind, 55% left before 4.8 s.
The video uses the tool's default look on purpose.

## Settled: do not reopen
<each thing Byron asked for or decided, in his words>
<pass B: what pass A said, what was refused, and why>

## Draft post text
<text>

## The evidence
<each file, one line on what it is>
You cannot play the video. Use motion.txt for anything about pace. Mark each claim about pace
or people as MEASURED or GUESS.

## Limits that hold
<seconds> at most. No sound. X's controls cover the bottom 17% on tap. Every shot must be the
real tool. <The look of THIS cut>: say so if it hurts this video, and what you would change.

## Answer, in this order, in under 700 words
1. Verdict: would a <reader of the quoted post> who has never heard of him stop, watch to the
   end, and click? Scores from 1 to 10 for: first second, first 5 seconds, aesthetics, design and
   typography, flow and pace, <love for the subject>, clarity of the tool, reason to repost, reason to click.
   Then: what does a viewer know if they leave at 5.0 s?
2. The three largest problems, each with the time it happens and what a viewer thinks at that point.
3. What works and must stay.
4. The recut you would post: a table of shots with seconds, what is on screen, the motion, and
   the caption (two to six words).
5. The cover: what is on it, and its exact words.
6. The post text you would use: short, plain, no hashtags, no emoji, no em dash, ending with the link.
7. The one change to make if only one is possible.

Read and extract frames only. Do not edit any file. Do not read the other review.
```

For pass B, use 450 words and replace item 4 with: "Must fix before posting, if anything. Then taste." Describe the present cut, not the last one.

## Settle the findings

1. Both raise it: do it.
2. One raises it with a time and something that you can see or measure: do it. The best finding of the first run came from one reader.
3. They disagree about a picture: render both at phone size and choose.
4. It breaks a rule in this skill: do not refuse it alone. Show Byron the finding and the rule. He reversed one such refusal in one line.
5. It breaks a request from Byron: refuse it, and improve that shot.
6. Pass B wants a new opening: compare the first 3 seconds of both, with `motion.txt`, before you change it. The first run took such a change and lost its early motion.

The scores show the weakest area in one review. Do not compare them between rounds or use them as a pass mark.

Send Byron one table: the finding, who raised it, what you will do. Add what stays and what you refuse.
