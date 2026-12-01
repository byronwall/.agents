# The explainer artifact and review handoff

One claude.ai page per prototype, built with the `byron-artifact` skill (its `template/page.html` and `template/check.py`). Byron shares these when he hands the prototypes to others, and walks them himself while recording feedback, so the page serves a reader who has never seen the task and Byron's own walk-through.

## Who builds it

One Opus subagent per page, all from the same brief, each with only its own prototype's sources (task, PR description, `evals/` reports, screenshots, mockups). Resume the same subagent for a second round so it keeps what it read. The orchestrator checks every page before telling Byron it's done.

## What the page holds, in order

1. **For the user**, first, because a page that only describes what got built misses how a user meets it:
   - a user-flow diagram grounded in the branch's code (`draftably`): each way in, what the user does, what the feature does for them, where they land;
   - the ways in, as a short list a reader can follow on the branch;
   - steps to follow while recording a walk-through (the Phase 10 input), each one click or question long;
   - feedback a user might give, and for each, the open decision it would shape (for example, "would you rather start from chat or from an existing answer?" shapes which entry point the feature keeps).
2. **At a glance:** a built screenshot beside the mockup it came from, and the top eval number.
3. **Planned vs built:** one row per planned item and per praised mockup, with a status checked against the code (built, partly, deferred with reason), and a count line computed from the rows. Tie it row by row to What it leaves behind.
4. **The walkthrough:** full-width pairs of mockup and built screen.
5. **How it was built and measured:** milestones, eval rounds against targets, councils, reviews, second-pass rounds.
6. **Where it came from:** Byron's intent in his words, the mockup rounds and his reads.
7. **Try it:** branch, seed, the plain start command (no flag, env var or URL parameter), what to click on the fixture, and **what's deliberately missing**: the core actions a user will reach for that the prototype doesn't have, so they meet them as known gaps rather than walls.
8. **Making it real:** how it would split into PRs, what it would take.
9. **What it leaves behind:** gaps, future work, known limits, and which background behaviours run (agent drafts, re-queries on open) so the reader knows what may change on screen by itself.

Every image carries `data-kind` (`mockup`, `built`, `diagram`, `chart`): mockups get the amber pencil tag, dashed frame and hatch; built screenshots get the dark camera tag, and their captions say where and when they were taken. Mockups built in the app's own styles look exactly like the real thing without this.

## The review handoff

Before Byron reviews or records: start the server from the branch with the plain command, warm it (open each way in once), run automatic agent work ahead of time or turn it off for the session, and clear eval leftovers from the fixture. Nothing he is reading should change under him.

## After a feedback round

Republish the page when Byron asks for it, not after every fix round. When he does, add a "What changed since the first explainer" part that lists durable new behavior apart from corrections (fix stale statements in place as well), a "How we got here" part per review round (what it found, what got fixed, what's open), and the open decisions with the settled ones removed. Label every image by the round of code it shows, and pre-fix frames as Before, using the after-shots the fix round saved.

## Checks before saying it's done

1. `template/check.py` passes (every image has a kind and a file; prints the `files` list).
2. The page holds at 375 px with no horizontal scroll.
3. **Read back the published URL.** After every publish, open the claude.ai link with the Artifact `read` action and confirm the new content is there. Checking only the local copy misses what Byron actually shares.
4. Link each page from its prototype task and the coordinating task, labelled with the page title.

## Browser traps

Page builders hit these repeatedly:

- Navigate to the page before resizing the window or taking a screenshot; a blank tab can't be resized.
- Never put a placeholder JavaScript call inside a batch of browser actions; run JavaScript as its own call.
- Take a fresh screenshot before clicking by coordinate whenever the page changed; prefer element refs.
- Use refs only after reading the current page, and scroll to them first if they may be outside the viewport.
- Serve local HTML with `python3 -m http.server` and open `http://localhost:<port>/`; browser panes often refuse `file://`.

## Retro

After the pages are published, write a short page retro in the coordinating task: what went well, what didn't, and the changes made to `byron-artifact`. Process lessons for this skill go to the feedback log (see the skill's Phase 10).
