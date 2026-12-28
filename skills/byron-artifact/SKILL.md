---
name: byron-artifact
description: "Byron's house style and template for Claude artifacts that explain a large body of evidence (PR stack, investigation, migration, review, proposal one-pager). Use when building or restyling an artifact or explainer page, \"make a Claude artifact\", \"one pager\", or a claude.ai/artifact link to rework."
---

# Byron's Claude artifacts

Byron reads these pages to understand a large change or a pile of evidence fast, then asks follow-up questions on specific areas. Every rule below is a correction he has already given at least once; [references/feedback-log.md](references/feedback-log.md) has his words and the pages they came from. Start from the template and these rules so the first version is close to done.

## Start

1. Follow the Artifact tool's own steps (the quickstart result already includes the `artifact-design` guidance), then build from this skill instead of designing from scratch. A deck, document or dashboard type still wins when Byron asks for one of those; this skill is for a page.
2. Copy [template/page.html](template/page.html) into the scratchpad as `site/<slug>.html`, with diagrams beside it in `site/d/`, mockups in `site/m/` and built screenshots in `site/s/`, so an image's folder says its kind. For a page you expect to revise, keep the head, body and script as separate files and join them with a small script, rather than patching one large file by hand. Keep its tokens, table, nav, viewer and hover-card code; replace the content and the `ITEMS`, `STACKS` and `LEFT` data. Delete the parts the page doesn't need rather than leaving them empty.
3. Read `byron-ui-taste` before changing the look, and run the anti-slop pass from `write-byron-voice` on all text before the first publish (see Copy).
4. Earlier pages are indexed in the local file `~/.agents/private/claude-artifacts.md`, when it exists. Read the closest one with the Artifact tool's `read` (pass `path: "index.html"` to save the full page) before building a page of the same kind.
5. A page people write to (a picker of mock-ups, a proposals board) keeps their picks in the page's shared collection, not in browser storage, and Claude reads them back from there. Load `artifact-capabilities` for it. The rest of this skill still governs the look.
6. **A proposal one-pager** (an epic, refactor or initiative pitched to teammates before it starts) starts from [template/proposal.html](template/proposal.html) and follows [references/proposal-one-pager.md](references/proposal-one-pager.md): big picture, a strict section order, no interactivity beyond the stop-after control, each number once, about 650 words. When the source is one task one-pager rather than separate research and plan documents, or the work has one fork the team must pick, follow that file's sections for both.
7. When the page's shape is a real choice (one big change versus many items, reviewer versus user audience), run `consider-contrast` inline for the structure, then continue.

## Structure

- **Header:** an eyebrow with the tracker key, owner and date; a short `h1` (the `<title>` is two to four words); a two- or three-sentence lede saying what changed and what is true afterwards; a `facts` row of four or five bold numbers (items, CI state, lines removed and added, who is asked to review); then one muted line saying what the page is for, such as "This page says where to look in the review and why. Findings belong in a separate document."
- **Sticky part nav** with numbered pills. The highlight follows a scroll check, not an IntersectionObserver.
- **Part 1 is the spine:** one row per item (PR, layer, finding) with number, name, one-line outcome, risk and size. A row opens a popover over the content, so nothing below moves, holding what it changes, the code to read first (labelled in plain words, with the file and line small underneath, linked to the exact line), the proof, what the proof didn't cover, and an amber "Not in the description" note where the code does more than claimed. `#item-X` in the URL opens that row. For a PR stack, the size column is a small bar of lines deleted that splits product code from fixtures and tests, with the numbers under it, and a Reviewers column marks the reader's own requests as "you" in the accent color. Under the spine, show how we get from here to there: the system as it is today, the system as intended, and the proposed delivery slices, side by side. A single before/after drawing of one concept misses that big picture; move it to the how-it-works part.
- **Group by kind first, then switch to by item.** Overview parts (what goes, how it works now, who notices) group by category and cite items inline. Once a part would list every item again (questions to ask, code-vs-description gaps, unproven areas, per-item diagrams), switch to one section per item in order: its diagram on the left; what to ask, the flag and what's unproven on the right.
- **Show kinds of change separately.** When the work removes things, separate whole subsystems removed (callers go too) from branches pruned (one option inside a step that stays) from paths rewritten (same job, new way). Define each kind in one sentence at the top of the part, then give each its own What / Before / After table.
- **Storage gets its own drawing.** When the work changes what is stored or where, add a before and after pair that names every store (tables, rows, files, outboxes), who writes each one and when, plus a table of Where / What it holds / Before / After.
- **Answer "rewritten or reused?" for the core subsystem.** When readers will ask how much of an existing system was rewritten, give a short section on how the two representations relate before and after, and a bucket table (reused unchanged, rewritten in part, trimmed, moved, deleted, new) with line counts.
- **Leave out what another in-flight change already covers.** When a parallel stack removes the same things, say so in one line with a link and drop the detail, rather than describing it twice.
- **A system explainer keeps the same bones.** When the page explains how something works rather than a change, the spine lists the operations or concepts instead of PRs; a "Reading the …" part defines the notation in a Notation / In plain words / Source table before any section uses it; then one section per operation, its diagram on the left and what to notice on the right; then a part that puts them together, the edge cases (missing values, errors), and "What it doesn't cover" in place of "What it leaves behind". Anything the page invents to save space (a condensed display, an abbreviation) says in its own heading that it is the page's, not the system's.
- **A prototype handoff leads with evidence.** When the page hands off a prototype or any partial delivery, use this order:
  1. **At a glance.** The questions it answers, with the strongest built evidence: a built screenshot beside the mockup it came from, and the eval number that moved most.
  2. **Planned vs built.** A count line computed from the table's rows (`22 of 36 built, 7 built in part, 4 not built, 3 dropped by decision`), then every item of the shaped scope, milestones and planned evals, grouped by area. Each row has a status (Built, Built in part, Not built, Dropped by decision, Added), one line on what's there or missing, and a link to where the page shows it. Check the status against the branch's code, not only the PR description.
  3. **What it does**, as a walkthrough. Each step is its text, then a full-width MOCKUP/BUILT pair, then any extra shots. The 340px figure grid makes screenshots too small to read, so keep it for diagrams.
  4. **How it was built and measured.** The milestone spine moves here as a drill-down, with its Where column (server, client) in place of Risk.
  5. **Where it came from.** The pitch, the intent and the mockup rounds come after the evidence, not before it.
  6. **Try it**, with the exact command and URL, and no feature flag or setting a reader has to know about.
  7. **Making it real**, then **What it leaves behind**. Every planned row that isn't fully built has a row there, and the leftover row links back to it; have the page's script log a console error when one is missing.
- **A findings handoff leads with the findings, and asks its owner nothing.** When the page hands a set of bugs or problems to the people who will fix them:
  1. The problems come first, then where they sit (the map or explorer), then how they were found, then the fixes, then open questions, then what isn't covered.
  2. Each problem shows highlighted code, a small table of the data it runs on, the expected result right beside the actual one with the wrong cells marked, one line on why, and a script to run plus the fix to copy. Run every example before publishing and build the tables from the output.
  3. The search part gives the steps in order and follows one finding from start to finish, so readers see it can be repeated.
  4. An interactive tool gets its own artifact, linked from the page. On the page, explain it with a zoom sequence from the whole view down to one item, and say that it's live.
  5. No internal IDs. Every pull request or issue number is a link with a few words. Have the build fail on a bare ID.
  6. Recommendations and choices for the page's owner go in a separate file, never on the page.
- **Name page sections "Section N" when the items are "parts".** Two numbered sequences both called "part" make links like "part 6" ambiguous.
- **"Who notices":** a Who / What happens / Action needed table in users' terms.
- **Close with "What it leaves behind":** a table of What / Kind / From / Tracked / Next move, where Kind is a red **Gap** (people hit it once this lands; raise it now) or a blue **Future work** (capture it so it isn't lost). Say nothing is tracked unless the row says so.
- **Footer provenance:** what was read and as of when (commit, date), and that nothing was posted or run live.
- **The page motivates the work and holds no verdict.** A page that sets up a review points at where to look; the review itself is a separate document. Keep durable facts in their system of record (task, PR body, repository) and link to them; the artifact holds no fact found nowhere else.

## Diagrams and the viewer

Every diagram opens full screen in the template's viewer. Never ship a diagram that only opens in a new tab or at its inline size. The viewer must:

- gather every diagram on the page into one carousel, in page order, with a "3 / 12" count and "Title · caption" (a middot, never an em dash);
- open fitted to the whole image, with −, Fit, 100%, + and Close buttons and large ‹ › buttons on a dark backing;
- zoom at the cursor with the wheel (pinch on trackpads and touch), zoom in on double-click, and pan by dragging, with no clamp so any edge can be pulled to the middle of the screen;
- take ← → to step, + − to zoom, 0 to fit, Esc to close, return focus to the thumbnail, and lock page scroll while open;
- never select text while dragging, and keep text sharp at any zoom. The template resizes the image instead of CSS-scaling it, because scaled SVG goes blurry when it settles.

When the diagrams already draw the code (colored ranges, annotations, before and after), don't add raw code panes or example browsers beside them. Unhighlighted text in nested rounded boxes with their own scroll bars reads worse than the diagram and clashes with the page; point to the source file in the task instead.

**Every image says what kind it is.** Mockups drawn in the product's own styles look like the real thing, so a reader can't tell them apart from screenshots (Byron's main note on one set of pages). Each `button.pic` carries `data-kind`: `mockup` (drawn to show a direction, not running code), `built` (a screenshot of the running thing), `diagram` or `chart`. The template draws them differently. A mockup has an amber tag with a pencil, a dashed amber frame and a faint hatch. A built screenshot has a dark tag with a camera and a solid frame. The viewer's title starts with the kind, and a mockup keeps its tag and a dashed outline while it is zoomed. Put the two-tag key under the facts row. Start each caption with the kind (`Mockup K · side panel`, `Built · Settings tab`), and end a built caption with where and when it was taken (`sample data, Nov 26`). Screenshots taken from outside the task folder are named in the footer. A mockup beside the screen it led to is a `.pair` headed MOCKUP and BUILT.

Inline, diagrams are `button.pic` thumbnails on a light `--figure-bg` panel (kept light in dark mode), in a grid of about 340px columns; one wide figure per page at most, capped near 90% of the viewport height. Each caption starts with a bold name and then says what the drawing found. **Pair every before/after drawing.** When two drawings show the same structure before and after (or today and intended, today and proposed), put them side by side in one `.pair` block: a header row with BEFORE at top left, the shared name in the middle and AFTER at top right, the two figures under it, stacking on a phone, where each thumbnail carries its own corner tag instead. Frame them strictly: a before drawing is `button.pic.before` with a red frame and a `.corner.c-before` tag, an after drawing is `button.pic.after` with a blue frame and a `.corner.c-after` tag, and those tags stay visible inside pairs. A drawing that shows only the before or only the after, or both in one drawing, gets a `.corner` tag (Before, After, Before and after) in its top-right corner and says so in its title, and points to its partner when there is one. The template has the CSS. Render draftably diagrams with `draftably inspect <file.draft> --svg > site/d/<name>.svg` and publish them through the Artifact tool's `files` with `root` set to `site/`.

## Look

- **Tokens:** the template's `:root` set: a blue-grey `--page` (#e9edf3) under a white `--surface` sheet with a 14px radius, `--panel` (#f5f7fb) for header cells and callouts, ink #161d2b, muted #5a6577, rules #dde3ec, accent #34557f, with the dark set under both the media query and `[data-theme="dark"]`. Inter for text, JetBrains Mono for numbers and code.
- **Type does the hierarchy:** `h1` 800 weight, tight tracking; `h2` 1.7rem 800; `h3` 1.15rem 700; small uppercase muted eyebrows and `h4` labels; body 16px, line height 1.6, prose capped near 760px.
- **Space separates; lines don't.** Parts sit 64px apart and per-item sections 52px apart. No `<hr>`, no border under the nav, no rule above parts or between items or above the footer. The only lines are row lines inside tables and the outer border of a table, popover or card.
- **One table style everywhere:** a rounded outer border, a `--panel` header row with small uppercase muted labels, a line between rows, no stripes and no banded column colors. A columnar list with no headings is a table missing its headings; give it headings.
- **Color means one thing each.** Content text is all `--ink`. Muted is only for small meta (numbers, sizes, file paths, captions). Red is only for high risk, removed, Gap and Not built; amber only for medium risk, "Not in the description", Built in part and the mockup tag and frame; green only for added lines in a code diff; blue only for links, the active nav pill, the reader's own "you" and Future work. Fills are pale tints; saturated color is for marks and small labels.
- Tabular numbers (`font-variant-numeric: tabular-nums`) wherever numbers line up.
- Monospace text turns ligatures off, so `!=`, `->` and `>=` show the characters the code has.

## Copy

- **Plain words first.** Describe what a user or developer sees or does ("Saving drafts offline", "Refusing an upload with a reason"), not class, file or function names. Code names appear only in the labelled code-level view or small under a plain label. Never a bare list of identifiers.
- **Ground every reference on first mention** in each part: `#101 Storage change only`, `TICKET-123 Client rewrite`. Hover cards on reference links carry the details (size, risk, reviewers, proof) so the reader keeps their place.
- **Anti-slop pass** with the latest `write-byron-voice` from `bdw-agents` (`git -C ~/repos/bdw-agents pull` first): no colon reveals, no "not X, but Y", no announcement sentences ("Changes implied by everything above."), no moral closers, no puffery or importance labels, no em dashes, no jargon in parentheses. Colons that introduce a list or a label ("Not proven: …") stay.
- Questions the agent suggests, rather than ones somebody asked, say so.

## Check before you publish

Run `python3 template/check.py site/<page>.html` first. It fails on an image with no kind, an unknown kind or a missing file, warns on em dashes and on thumbnails with no kind tag in the HTML, and prints the supporting files for the Artifact tool's `files`.

The built-in browser isn't signed in to claude.ai, so check a local copy over HTTP. Never open a `file://` path: the browser pane's page tools refuse local files ("page tools can't act on it here") and screenshots come back blank. Serve `site/` with `python3 -m http.server <port> --directory site` in the background under the `deadline` wrapper where one exists, `navigate` a fresh tab to `http://localhost:<port>/`, reload with a cache-busting query each time, and stop the server when you're done.

Drive the browser pane in this order, or the calls fail (ten failed calls across three page builders on November 27):

1. `navigate` first. `resize_window` and `screenshot` on a blank tab fail with "This tab is blank".
2. Then `resize_window`, then `screenshot`.
3. Take refs from a fresh `read_page` or `find` after every navigation or reload, and click by ref. Coordinates from an older screenshot point at the wrong thing once the page has changed, and a ref outside the viewport needs `scroll_to` first.
4. Put only real tool names in `browser_batch`. A placeholder such as `javascript_exec_placeholder` stops the batch; call `javascript_tool` on its own.
5. Fetch a local server only from a tab already on that server's origin, or with `curl` in Bash. A `javascript_tool` fetch to `http://localhost:<port>/` from a page on another origin fails (16 failed calls in one dashboards review on November 30).

- Desktop width and 375px in dark mode: no sideways scroll, no overlapping columns, the nav stays one scrollable row on a phone.
- Open a spine row, a hover card and the viewer: a mockup shows its tag and dashed outline, fitted on open, drag pans without selecting text, arrows step through every diagram, Esc closes.
- Scroll to the last part and confirm the nav highlights it.
- The console shows no errors.

Publish with a one-sentence `description`. Then read the published page back with the Artifact tool's `read` action (its URL from the publish result), and do it again after every republish: confirm the title, every part heading and every image path you meant to ship are there, and that no supporting file is missing. The published link is what Byron shares, and on November 27 three pages were called verified from local copies while nobody had opened the published ones. Say in the reply what you checked, local and published, and what you didn't. Republish to the same path for each later round. Before the first publish to an artifact URL this session didn't create, `read` it first. If a publish is refused because you hadn't viewed the live version, merge your changes into the version the refusal hands back and publish that; never resend the same file (six refusals across three page builders on November 30).

## After a round of feedback

When Byron corrects something this skill didn't cover, fix the page, then add the correction to [references/feedback-log.md](references/feedback-log.md) and the rule here in the same commit to `bdw-agents`, so the next page starts from it.
