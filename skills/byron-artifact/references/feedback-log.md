# Feedback log

The corrections behind each rule in `SKILL.md`, with Byron's words and where they came from. Add new rounds at the bottom with a date, and fold the rule into `SKILL.md` in the same change.

## First page (November 20, 2026)

The page whose look became the default.

- Viewer: "revise the artifact so that all of the images open in a view box that way you can pan and zoom and make sense of them. And ideally the view box would be carousel style where you can just [arrow] and go through them all."
- Look: "make it stylistically look like this example here, where the colors are much more blue-tinted and the main reading surface is a white background." This produced the blue-grey `--page`, white `--surface` sheet and the token set in the template.
- Content: asked for the missing diagram of how the data is actually stored, old versus new. A page about a change needs the before/after drawing of the thing that changed.

## PR stack page (November 24, 2026)

Six rounds, in order.

1. Brief: explain an eight-PR stack, pair the diagrams with explanation and code or call-stack diffs, and "give me a feel for where we've removed whole categories of stuff versus where we've removed branches." Purpose: "make sure that it all visually checks out. That way I can just ask follow-up questions on specific areas." Ran `consider-contrast` on the page shape first.
2. "Make it 10 times better… think deeply about the most useful information for somebody who's coming in to review this… get all that information kind of just within reach… use my preferred styles," pulled from the first page. Then: "make sure that all of the images and diagrams open up in a view box that allows for panning and zooming." Result: the layer table as the spine, a popover per row, hover cards on PR links, deep links `#pr-N`, the carousel viewer.
3. Grouping: by category is right for what goes, how calls change and who notices, but "once we get to diagrams… I want to switch over to a PR-specific view," because the questions, the code-vs-description gaps and the unproven parts each listed every PR. The closing "what's left" section is "a really good section… what are the changes implied by everything we just did?" Split it into future work to capture versus legitimate gaps. And "avoid having this turn into a giant review document. This is just meant to motivate the review… a separate document… is the actual review."
4. Visuals: "The striping on the tables is just confusing. I don't like having color alteration going down the page… use padding, grouping, typography to indicate togetherness or separation." "These things are like a columnar layout, but they're not really a table because we don't have headings." "Color is just changing all over the place… banded columns on text color." And the red lists of class and file names: "for most people it just looks like random symbols and file names… either translate it into… a normal description of what's going on, or just not show it… ground it in what the user actually experiences or maybe a top level dev thing."
5. "Pick a single style for tables… The one that has a background color on the header and has horizontal lines looks the best… use that one everywhere." "We've got tons of horizontal lines just separating content. Let's get rid of all those… typography, grouping, padding, spacing… without adding lines all over the place."
6. "Use the anti-slop skills from my Byron Voice skill… pull down the latest version." Fixes were colon reveals, one "not X, but Y", an announcement sentence, jargon in parentheses, and an em dash in the viewer title.

Agent-side lessons from the same session:

- The built-in browser isn't signed in to claude.ai, so check the page through a local static server.
- The local copy needs its own `<meta charset>` and viewport meta; without them middots turn into mojibake and the phone check runs at 981px.
- A wide row of columns overlapped (size over reviewers) until checked at desktop width.
- The part nav highlighted the wrong part with an observer; a scroll check fixed it.
- Use a cache-busting query when reloading the local copy, or the screenshot shows the old version.

## System explainer page (November 24, 2026)

The first version added a four-pane code and output browser over every example under each diagram.

- "I don't like the styling though on the examples… we've got a bunch of scroll bars and rounding and all sorts of things. It's all just kind of goofy and a little bit inconsistent with the rest of the styles."
- "As I look at them, they're just sort of like categorically worse than the diagrams. They don't have color and they're not well organized… let's just remove the examples." The rest of the page (spine, notation table, per-operation diagram and text) stood as built.

## Server change page (November 24, 2026)

One round after the first publish, with a sibling page on a prototype.

- Storage: asked for a clearer diagram that breaks down each store, and one more that shows exactly what the app keeps in each.
- Overview: a single before/after drawing of one concept "kind of misses the big picture, which is how do we get from here to there." Move "server today", "server as intended" and "proposed incremental delivery" to the top.
- Scope question: how much of the work rewrites the core system and how much reuses it, so explain how the two representations relate.
- Overlap: when another in-flight change already removes the same things, "we really don't need to talk a whole lot about that."
- Round two, both pages: "any place where we have a before and an after diagram, I just want them to be side by side," annotated 'in the top left and top right as before and after.' A lone before or after is fine, but the label must make that clear.

## Earlier asks that point the same way

- October 14 and 23, 2026 (plan viewer graphs): an expand control into a full-viewport modal with drag to pan and wheel to zoom; "allow for overpan so that I can place items from the far left edge of [the] graph on the… right edge of my screen"; then "add fit to graph and reset zoom."
- November 5, 2026 (map zoom): "when you zoom in really tight, the text is blurry, almost like it's an image… I really, really don't like the blurry text when I'm zoomed in." The template's viewer resizes the image rather than CSS-scaling it for this reason.
- November 19, 2026 (plan viewer images): an inline image is never taller than about 90% of the viewport; the full image is one click away.
- October 26, 2026: artifacts hold no unique facts. Durable findings go to PR bodies, the repository or the planning task, and the artifact links to them.

## Prototype handoff pages (November 27, 2026)

Three pages, one subagent per page from the same brief. Byron: "all of these artifacts are actually quite nice." One round after the first publish.

- Mockups vs real: "make it abundantly clear when an image is a mock-up versus a real image… Icon in the corner, a thin yellow overlay or something… Since the mock-ups are so close to reality, it becomes very confusing." Fixed with `data-kind`, an amber pencil tag, dashed frame and hatch for mockups, a dark camera tag for built screenshots, the kind in the viewer title, and a key under the facts row.
- Scope: "questions around how much of the proposed scope got implemented versus what's left." "What it leaves behind" alone didn't answer it; each page gained a Planned vs built table with a computed count line, tied row by row to the leftovers.
- Then a 10x pass on each. All three builders independently moved the built evidence ahead of the origin story and the milestone spine.

Agent-side lessons from the same session:

- The template's `.kind` class (Gap and Future work labels) collided with the new image-kind tag; it is `.lk` now.
- `ul,ol{display:grid}` let a long command in a list item widen the page to 2,039px at 375px; `li{min-width:0}` fixed it.
- The viewer backdrop at 0.97 alpha let light thumbnails show through on a phone; it is opaque now.
- All three builders wrote their own assemble-and-check script on round two. `template/check.py` now does the shared part.
- Two builders found their task's planning notes out of date against the branch (a start command, a storage claim); check status against code, not only the PR body.

## Agent retro on the handoff pages (November 30, 2026)

From the November 30 agent retro, not a direct correction. Three page-builder subagents on November 27 made the same browser mistakes ten times (resizing a blank tab, a placeholder inside `browser_batch`, clicking stale coordinates, refs outside the viewport), and the pages were called verified from local copies while the published versions were never opened. The browser order and the read-back after every publish in "Check before you publish" come from that.

## Proposal one-pager (December 3, 2026)

A teammate-facing proposal for a server lifecycle and configuration epic. Byron first picked from five written presentation options: a hybrid of a decision-memo header, a walkthrough of one action through the code, a milestone ladder, and before and after architecture. He framed it for developers: "we're talking about refactors here, so I think it's okay to actually be a little bit more developer focused." The first build was "pretty good" except for these, which became [proposal-one-pager.md](proposal-one-pager.md) and `template/proposal.html`:

- A scenario picker with tags and a changing table: "I don't know why it's interactive. All of it's just like hideously complicated… Either show a single table if the information's good or don't, but please don't make it interactive. Having interactivity in these things is terrible." The stop-after control over the milestones stayed: "I kind of like that."
- Before and after needed a stricter visual: "on the before ones we put like a red border on them or something, just so that it's clear that those are before."
- The asks section: "overly focused on specifics… this is just a proposal. We don't need to talk about all this other stuff."
- Repeated numbers: a line count in the header that showed up again below was "not super helpful… Just focus on, 'Here's the work to do.' We don't need to put numbers on it all over the place."
- Wording: "What the function does in order. I don't think we need to say in order." "It's not actually easy for somebody to scan it. It's just too many words. It's overdone still." Run the voice skill over it.
- Scope: the research can be shared separately, "so the one pager doesn't need to hold all of that." The diagrams were "pretty good."
- Afterwards: these one-pagers "need to convey the big picture rather than digging into the micro," backed by finer detail so it's clear the work is feasible, with their own guidance to invoke when it fits.

## Removal proposal from a task one-pager (December 3, 2026)

A proposal to remove an observability system, built from a single planning one-pager without separate research and plan documents. Byron's read of the first version:

- The premise was off in a way the code didn't show: every instance was already configured to send to the other backend, so the system being removed received almost nothing. Check what is actually sent, not only what the code can send.
- "I'd be careful saying [no one] watches them. I don't think that can be easily confirmed." Don't assert an absence you can't check.
- A small usage count he hadn't known was interesting, but "we don't necessarily need to put it in the proposal here."
- Done when: "lines of code on this is just not that helpful. If the skill is prompting that to be included, we should go revise the skill. These static analysis driven metrics are only useful in certain scenarios." Measures became behaviour on a running system.
- The separate part for the one open choice worked: "I like that we're specifically calling out [that choice]."

## Findings handoff page (December 28, 2026)

A page handing a set of bugs, their fixes and an explorer to another team. The first version explained the work and helped Byron decide what to do with it. He recorded a walkthrough of it.

- Each finding: "I want the query to have syntax highlighting… I want a data table for each one. And just a touch more information." The expected and actual results had to sit closer together. "Getting this well communicated is I think the most important thing."
- Order: "flip this around so that we've got the practical, here are the problems," then the map of where they are, then how they were found.
- The search needed "a bit more detail or content about exactly how it was done. That way people understand it's a repeatable process."
- The interactive map "just looks like it's static": "zoom into it and show that it's got like really rich details when you zoom in." He also wanted it served as its own artifact, so "people can go explore."
- IDs: "people don't know what the IDs are," and numbers should be links.
- Audience: the page "switches over to more like operational questions for me to answer, rather than just info to handoff… I want this artifact to be exclusively focused on info to handoff."
