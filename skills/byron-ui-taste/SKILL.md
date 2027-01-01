---
name: byron-ui-taste
description: "Byron Wall's UI and diagram preferences: ten hard rules (no layout shift, dense, summary first, true counts, one look per entity, 100ms clicks, clean type), plus how data-dense apps handle drill-in, hover cards, tables and wide screens. Use before designing, restyling, \"punching up\" or reviewing any interface or diagram for Byron; `10x`/`100x` audit against it."
---

# Byron UI Taste

Byron reviews UI on a large monitor and works through it quickly. He wants calm, dense, stable screens where the most useful thing is obvious. Each rule below is a correction he has made more than once.

**How to use this skill.** Load it in full before you design, build or review. The hard rules come first: check every screen you change against each one, and treat a miss as a defect unless the app chose otherwise (next paragraph). The sections after them hold the detail and the patterns he has approved. **For a screen that a person explores over several clicks (records, tables, charts, dashboards, inspectors, maps), also load [references/dense-apps.md](references/dense-apps.md) before you lay it out.** It says what each click, hover card and panel does, and how to use a wide screen.

**The app's own choices win.** Everything here, hard rules included, is a default for when the app hasn't decided. ("The overrides truly need to dominate. We can't come in with global guidance that contradicts what an app wants to do", Dec 2026.)

- Read the app's design guide (`DESIGN.md`, frontend standards) first. For a new app or a new kind of feature, ask the designer what they want different before you design, and write the answers in that guide.
- An explicit choice needs no reason and no argument. It counts when the guide, an approved mockup or the designer says it. A pattern that is only sitting in the code is not a choice.
- When building, follow a choice that cuts against a rule here without changing it or raising it. In an audit, flag it as the app's choice, with what it costs, and don't count it as a defect.
- When someone complains about usability and such a choice looks like the cause, say so and apply the rule here.

## Hard rules

1. **Nothing moves when I interact.** No click, toggle, filter, search, hover, expand, select, data load, count change, badge, icon, toast or scrollbar may move or resize anything else on the screen. Why: he works fast, and a target that jumps makes him misclick ("very gross", Dec 2026, when toggling a filter made counts change width and the toolbar slide).
   - Reserve space for the largest value: counts keep room for the most digits they can show, with `tabular-nums`. Controls whose label changes (a picker showing "Authors", then "you" plus an avatar) get a fixed width and an ellipsis. Table columns take their width from the unfiltered data, not from the rows a filter left.
   - Show detail in an overlay (popover, hover card, peek) or in space reserved before it is needed, never by pushing content down. Loading reserves the final height. Use `scrollbar-gutter: stable` where a scrollbar can appear. A state never changes a control's size (see "Controls and states").
   - The only allowed change is a whole view replaced by another, such as an empty state in place of a table.
   - Check: in the browser, record `getBoundingClientRect()` of every toolbar control, column header and first-row cell, do each interaction, and compare. Any move over 0.5px is a defect. Do this with real data, not by eye.
2. **Dense, but never stretched.** "Over-padded", "airy", "floaty", "too cardy" and "over drop-shadowed" are his most frequent complaints. Why: on a large monitor, idle space hides the content he came for. Tighten padding before adding anything. Group with sections and whitespace, not stacked cards; never nest cards or borders. Size buttons to their job. Cap a table, chart or paragraph at the width its content needs, and use the rest for a second column: "we're just filling it, things are wide and then they're impossible to read" (Dec 2026). Check: real content fills the first viewport, no card sits inside a card, and no table has a gap wider than its widest column.
3. **Summary first, detail one step away.** Show the few items that matter, ranked, and put the rest behind one hover or click. Why: a long list "just goes on and on", and detail shown inline for every row buries the summary (Dec 2026).
   - Rank a long list by relevance first (the canonical item, such as the task whose title names this PR), then by most recent edit. Show about 8 rows, then **Show N more**, which stays open for that item.
   - Per-row detail (where a document mentions the item, evidence, sub-sections) goes in a hover card or popover on the row, not under it. Each entry in that card links straight to its place.
   - One floating layer at a time: a card or popover never opens another ("it frustrates the user immediately", Dec 2026). Something with levels of its own gets a full page or canvas. No hover card only repeats what the row shows.
   - A long table opens in full over the page, never by growing in it. Prose behind a picked answer may open in place, in space its selector owns.
   - Check: no list on the screen shows more than about 8 rows before a "Show more", no row expands inline to show its detail, and nothing opens from inside a popover.
4. **Every number is true for what is on screen.** A count reflects every filter, search and scope currently applied. Why: "it says 6, but there's only 3" (Dec 2026); one wrong count makes him distrust the rest. Compute each count from the same list the view renders, under the filters already set. Check: try each filter alone and together, and compare each count to the rows shown.
5. **I can read state and order at a glance.** Show the facts he scans for on every row: who (an avatar), how big (`+120 −40`), and the state he acts on (draft or ready, failing, approved), with the same icon everywhere the item appears. When a list has a direction, show its anchor, such as the base branch at the top of a commit list, so nobody has to guess which end is newest. Why: "I can't tell which direction these go"; "something can be reviewed but still a draft" (Dec 2026). Check: a newcomer can answer "which is newest?" and "is this ready?" without hovering.
6. **One thing, one look.** The same entity (a commit, a PR, a task) renders through one shared component everywhere it appears, with the same icons, facts and actions. Why: he asked for commits to be "consistent across everywhere that we display commits" (Dec 2026). Check: search the code for every place the entity renders, and confirm they share the component.
7. **Keep my place, and say what I'm looking at.** Opening something from a peek, hover card or link lands on the exact section, not the top of the page, and a refresh keeps the selection (put it in the URL). A single click on an index row shows it in place (inspector, reader column or peek); leaving the page takes an explicit open (see "Interaction"). Back restores the selection, filters, expanded parts and scroll; Escape closes only the top layer. The page's top names the kind of thing shown, how he got there and every filter in force. Why: "I lose the section reference, and so I have to go scroll again"; "it is not clear if this is a filtered query at all" (Dec 2026). Check: open a deep item from each entry point (click, Enter, the Open button), confirm it lands on the section, then press Back and compare.
8. **Every control shows its states; focus is selection, not a ring.** Hover, pressed and pointer cursor on every interactive element. Keyboard focus lives at the level of the app's own highlight or selection: moving focus moves the selection, and there is never a second "focused but not selected" layer to track. A control with no selection model reuses its hover look on keyboard focus. Text fields show the caret and at most their hover border; containers and disabled controls get no highlight. Never the browser's native focus ring, and no ring of your own. Why: "it never works to just put a giant blue ring on everything"; a separate focus layer means "multiple layers of what am I interacting with?", which he calls "a huge red flag" (Dec 2026); "to the extent we want to indicate focus, we really should be combining focus and a highlight, like the hover state… That way you don't have an extra state for focus" (Dec 28, 2026). Accessibility will be handled separately; don't bring rings back to meet it. Check: `audit-states.mjs` exits 0, and arrowing through a list leaves exactly one highlighted row.
9. **A click answers in about 100ms.** Why: a 2–3s click is "terrible" (Nov 2026). Check: measure click to paint (see "Speed").
10. **Clean structure and type.** Each region has one clear hierarchy: one row per entity, a title, then one muted meta line. No grab-bag of mixed sizes, weights and pills. Why: a list he called "messy… poorly structured and the typography is kind of gross" (Dec 2026). Check: at most 3–4 type sizes and 2 weights in a view, and each row in a list has the same shape.

## Name the app's signals first

Before you design or restyle an app, list how it shows each state and move, in its design guide (`DESIGN.md` or similar), with one CSS token or shared class for each. ("You should really think deeply about how you're going to indicate all these stateful transitions. That way they're consistent throughout", Dec 2026.)

- Cover at least: a link that navigates, a record he can click, hover, pressed, selected, current page, filtered, needs a look, error, and disabled.
- There is no house color for "needs a look" and no house look for a link. Where the guide is silent, pick one treatment, write it in the guide and say so.
- One treatment means one thing. An underline may mark clickable records in one app, navigation in a content site, or the current tab, but only one of those in any app.
- Check: for each signal, find its line in the guide and its token in the CSS, then search for places that show it another way. A signal with no entry, or with two looks, is a defect.

## Borders, pills, and color

- No border around content that is one line tall. Bordered one-liners read as "chipification".
- No side or left accent borders on cards, contents lists, or callouts.
- Pills only where they carry state, and sparingly. A screen full of pills is "a mottled mess".
- Prefer an icon or color on a consistent left rail for status over a text pill that pushes titles around.
- Code blocks are light, not black, and wrap by default.
- Never dump raw text into an unstyled monospace `<pre>` box. Prose such as an agent prompt, a message or a note renders as Markdown on its own surface (a pale tint or a raised panel), so it reads as something special. Real code (SQL, a rule, a command) gets a highlighted code block. ("Just dumping raw text monospaced… that's pretty much never good", Nov 2026.)
- Fills are soft and low-chroma: panel, row, node and group backgrounds use pale tints, never saturated color. Save saturated color for data marks (a metric's value, an edge, a status dot). Text on a tint must read easily; blue text on a blue fill is a common miss. ("Background colors are too strong and saturated"; "too saturated… almost look like nodes".)

## Links

- Never underline something just because it is a link: "that never works in a data app because you end up with underlines all over the place" (Dec 2026). Use an underline sparingly, for the one purpose the app has named (see "Name the app's signals first").
- Where the app has named nothing, links are colored text only: same weight as body text, no underline, no background fill.
- Links that do the same thing share one subtle hover. Do not give one type (for example tasks) a different hover.
- Never break a link across lines.
- External references get a small source icon (GitHub, Linear, Jira, Slack, task). Detect references only when they are standalone tokens, never inside branch names or paths.

## Truncation and disclosure

- In lists, show the full text. Lists are for reading, not inline references.
- Truncate only inline references, around 28–48 characters, and back them with a hover card (not a `title` attribute) that adds information beyond the name.
- Every truncation needs a way to see the full content.
- A list pane never scrolls sideways. Set `overflow-x: hidden` on list panes, cap every chip to the row width (`max-width: 100%` with an ellipsis), and give long values a short form. One sentence-long chip (684px) made a whole list scroll sideways (Nov 2026).
- Hover cards sit close to the trigger, above everything else, and never over the value they explain. Remove hover cards that only repeat what is visible; Byron finds them annoying.

## Worst-case data

Before you report a data screen as done, show it with hostile data.

- Text columns in flex or grid get `min-width: 0` (`minmax(0, 1fr)`). Icons,
  avatars and row actions get `flex-shrink: 0`.
- Emails and URLs get `overflow-wrap: anywhere`.
- Never truncate a number, amount, date or other compared value.
- When names differ at the end (paths, hashes, files), truncate in the middle.
- Numbers that change or line up use `tabular-nums`. Format numbers and plurals
  with `Intl`. Guard `null` and `NaN`.
- Test 0, 1, page size + 1 and 1,000+ items, the longest value the schema
  allows, and 200% zoom. Report a field with no length limit.
- Swap fixtures where data enters, behind a dev toggle in the URL. Do not edit
  markup to force a break.

(Adapted from Emil Kowalski's `break-ui` skill, MIT.)

## Entity hover cards

Byron likes dense hover cards on entity links (a company, person, project, or task). The goal is to understand the entity without navigating to its page: the card previews what a click would open.

- Add a hover card to every entity link whose page holds more than the name ("a universal rule", Dec 2026). A card that saves a page visit is better than a link alone.
- Open after a slight delay, about 400–500ms, so a passing pointer does not open it. Open at once on keyboard focus.
- Keep it open while the pointer is on the link or the card, with a short close delay (about 150ms) to cross the gap. Links inside the card must be clickable. Esc, blur, and click close it.
- Make it dense: the facts most useful in this context, not a copy of the page. For a company seen from one of its products: what it does, size, location, concerns, and its other products with the current one highlighted.
- Use a compact layout: a header with logo, name, and status badges; a label/value grid with joined values (`Founded 2016 · San Francisco · 200–500 people`); clamped notes; a short ranked list with "+N more"; a footer link to the full page.
- Render it in a portal with fixed position, so a scrolling pane cannot clip it. Flip it above the trigger when there is no room below. Keep it about 400–450px wide.
- Read from data the page already has (the shared index). Do not fetch on hover when the data can come with the list.

## Choices that change a picture

From the three creative tools (Dec 2026). They hold for any control whose effect is visual: a style, a theme, a layout, a chart type, a setting of a model.

- **The option is a picture of its result,** made from the current item by the real renderer, with the name as a small label. "It says 'fern' but I don't know what that is." It is clear at rest, and clearer on hover.
- **Show every value at once,** in a row or a grid with two axes, in place of a slider and one result. "We are showing 1. We should show ALL and label them." Put a plain word and an arrow on each axis, and time goes to the right. Do not draw the current state again: a line marks "now".
- **Keep all the choices on one side of the work.** Split around it, they do not read as one scale.
- **Explanation does not lie on the work.** "I think we don't want to mix explaining with art." Give it its own page or panel.
- **A look setting never changes the content,** and a mode changes only when he changes it.
- When you ask Byron about a look, do the same for him: three or four lettered stills on one sheet, before you build.

## Hierarchy and placement

- The most useful content goes at the top. Completed and deferred items are hidden by default behind a toggle and rendered below the active work when shown.
- Primary actions sit at the top, aligned with the content they act on, not at the bottom or far right.
- When something has low value, remove it rather than restyle it. He regularly deletes secondary links, unused pages, decorative logos, and sidebar buttons.
- Offer the same action everywhere the same item appears.
- Every breadcrumb segment is clickable, and a child document always offers an obvious path back to its parent.
- Keep prose at a comfortable reading width; let tables bleed wider than the text column.
- In two-button dialogs, spread the buttons so the next action is clearly the primary one.

## Signal rows and drill-down

Byron called the result of these rules "awesome" and "really nice" (Nov 2026). Snapshots of a vendor review: [rows at rest](references/snapshots/signal-rows.png), [the model popover](references/snapshots/signal-rows-model-popover.png), and [the requirements popover](references/snapshots/signal-rows-requirements-popover.png).

- One row per signal: a label column, a small fixed-width mark (bar, scale, or pips), and one line of text. Related signals share one grid and one row style, with no dividers or cards between them.
- Show the summary; put the full detail one click away. The whole row is the button. It opens a popover anchored under the row, over the content below, so nothing shifts. Only one popover is open at a time. Esc or an outside click closes it. A small chevron at the row's right edge turns when open; the open row keeps its pressed tint.
- When a signal has many parts (17 model answers, 10 requirements), the row shows only the few that matter most. Rank misses first, then unsettled answers, then the strongest wanted features. Leave out parts that are nearly always the same; they say little.
- Color only what needs attention: red for a miss or red flag, amber for an unsettled answer, green for a wanted feature, neutral gray for everything else. A screen of green "all fine" marks is noise.
- Show a probability as a thin bar plus a tabular number. Group the full set under small caps headers (Gates, The work, Red flags). Byron liked this grid enough to keep it, but in the popover, not inline.
- When items in a one-line summary may not fit, let them wrap onto a hidden second line (`flex-wrap` with a fixed height and `overflow: hidden`), so an item drops out whole instead of being cut mid-word.
- Replace a guessed signal when better data exists. Rows that guessed role and location from the title went away once model answers from the full text were available. Do not show both.

## Detail panes and sticky headers

Byron called the result of these rules "really nice" (Nov 2026, on a master/detail app with record and entity panes). Apply them to any detail pane beside a list.

### The sticky header

- The header holds everything needed to act on the record, in three fixed-height lines, and sticks to the top of the pane:
  1. Logo, the name, and the actions at the top right. Long names clamp to two lines; never cut a title to one line with an ellipsis.
  2. The description directly under the name (one line, cut with an ellipsis), or the key facts joined with ` · ` (place, pay, date, a link out). Facts that don't fit drop out whole (the hidden-wrap rule above).
  3. Section links.
- Put the description in the header, under the name. Byron asked for this twice; a description lower in the body is not enough. Show the full description in the body only when the header line is cut. Measure the cut with a `ResizeObserver`, not a character count.
- Actions sit at the top right of line 1, not in a row of their own. Keep only the actions for the job at hand (for triage, two buttons). Move the other actions next to the section they act on.
- The header spans the full pane width and has no gap above it. Remove the pane's top padding when the header is present (`.pane:has(> .doc > .head)`); a negative margin on a sticky element does not work. Show a soft shadow only after the pane scrolls.
- Shared panes share one header component. When a second pane needs a sticky header, extract it, so a fix to scrolling or marking reaches both.

### Section links

- Each link reads `Label count · hint`: `Checks 12 · 5 partial`. Put a dot between two values; never let two numbers touch.
- The hint says what the count does not. Leave it out when it repeats the count (`Tasks 13 · 13 open` becomes `Tasks 13`) or only adds a unit (`9 runs` becomes `9`).
- Color a hint only when it needs attention: red for a failure, amber for a weak spot. Draft or unverified data stays neutral, never green.
- Mark the section in view. A section counts as "in view" once its top passes a line about 30% down the visible pane (at most 200px under the header). The header's bottom edge as the line marks the section above the one being read.
- At the end of the pane, mark the last section.
- After a link click, keep that section marked until the user's own wheel, touch, key, or pointer input. Otherwise the end-of-pane rule marks a different section.
- Scroll with a computed `pane.scrollTo` that subtracts the header's measured bottom plus a small gap. `scrollIntoView` hides the section under a sticky header, and it fails on a section inside a `display: contents` parent.
- Hide hints when the pane is narrow, with container queries on the pane (`container-type: inline-size`), not media queries. The pane's width depends on the list beside it, not on the window.

### The body

- Order sections by the next decision: what blocks or fails first, then what to do next, then reference text.
- Sort a checklist worst first: gaps, then weak evidence, then partial, then met. Fold the met rows to one line each and put their evidence in a popover.
- Put an action next to the thing it acts on: a "copy prompt" button in the heading of the section the prompt is for, a stage select in the heading of the stage section.
- A button is primary only when the record's state makes it the next step. The same button on a record that is new or rejected is secondary.
- A section is one of: a heading plus content with one shared gap token. No card box around a section that already has a heading.
- Keep the source's own headings. Do not put one added heading ("Full text") over a body that holds several sections; it mislabels the others. Style the source's headings to match the pane's section labels.
- Counts in a section label take the label's size, at a lighter weight.

### Structure and density

- Use section links, not tabs, for a long detail pane. Tabs hide content; links keep everything readable in one scroll and still give one-click access.
- Each fact appears once. A summary row that repeats a section below it scrolls to that section instead of opening its own copy. One action has one home: remove a header copy of a button that its section already has.
- Merge small related blocks into one line. Red flags joined the "why this fit" line, in red, instead of taking a block of their own.
- Secondary facts and link-out lines (website, profiles, founding data, funding) go in one profile popover opened from the header. Do not add a facts panel to the body.
- An empty section shows `–` in its section link and takes at most one line in the body. Do not give it a full box.
- Group a list inside a pane by state: in progress first, then open, then closed. Dim the closed group with one opacity on the group, not on each row as well; nested opacity compounds.
- On a wide pane, put short sibling sections side by side in bands. Collapse to one column under about 600px of pane width.
- As the pane narrows, drop facts in order of value, lowest first (a badge, a website link), with container queries. Never let the important facts wrap into a second header line.
- A popover anchored near the right edge of the pane opens leftward, so it stays inside the pane.
- Filter segments use short labels (`None`, `Unchecked`) with the count in a lighter span after the label.

### List heads and task lists

- A list pane's head (tabs with counts, then the filter and toggles on one line) sticks to the top of the list, like a data table's header. Two lines at most. Shorten a tab label before you let the tab row cut off its last tab, and measure that the last tab fits.
- In a task list, put an item's reason under its title at full width. A narrow side column for the reason turned one-line items into five-line items.
- List open items before done ones, but set that order once per load. Re-sorting when a box is ticked moves rows under the pointer.
- Mark data that is out of date where it shows: a daily brief from yesterday says so in its header.

### Names and values

- Show a human name, never a slug or file name, when one exists. When the linked record is missing, fall back to the item's own title, its short description, or then its file name. Never show a blank title.
- Trim a trailing period from each item before you join items with ` · ` or `, `. Otherwise a joined line ends in `..`.
- A link inside a meta line inherits the line's font size. It may keep its weight.
- Values that can be a full sentence (a free-text "stage" or "status" field) need a short form for chips and headers. Drop the value from the chip when no short form exists, and keep the full value in the detail view.

## Interaction

- Never use `window.alert`, `window.confirm`, or `window.prompt`. Ask for input (a reason, a note, a name) in a popover anchored to the control that started the action, with an auto-sized text area, Enter to submit, and Esc or Cancel to back out. Confirm a destructive action in that popover or with an undo. Show an error as an inline message or a toast. ("Very gross … just terrible", Nov 2026, about a `prompt` dialog.)
- Interactive states are a must-have, not polish. A UI that lacks them is not complete; do not report it as done. ("Table stakes", Nov 2026.) Every interactive element (button, link, clickable row, tile, toggle, chip, tab, menu item, icon button) has all four:
  - A visible hover under `@media (hover: hover)`. A one-shade text color shift on small text does not count. Fill the row or the control, or change the color clearly. (Nov 2026: srcly file links went blue-600 to blue-700 on hover, and Byron saw no hover.)
  - A pressed state (`:active`), as slight as it can be and still show: a color change by default.
  - No focus ring, native or custom. Set `outline: none` on focusable controls so the browser's blue ring never shows. Keyboard focus uses the control's hover look.
  - The pointer cursor, or a cursor that names the action (`zoom-in`, `grab`, `move`).
- Tailwind 4 gives `button` `cursor: default`. Every button then looks inert. In a Tailwind 4 app, add `button:not(:disabled) { cursor: pointer; }` to the base layer.
- When a link sits in a row, the whole row is the hover target and gets the fill. A small standalone text link changes color clearly instead, or uses the hover the app has named.
- The current tab or radio does nothing on click, so it needs no hover, pressed state, or pointer.
- A control that appears on row hover also shows on `:focus-within` and under `@media (hover: none)`. Otherwise keyboard and touch users never see it. Showing it is not a ring: reveal the control, don't outline it.
- Write the states once, on the shared component, in the app's own system:
  - Raw CSS: in the "Controls" section. Start from [references/controls-layer.css](references/controls-layer.css).
  - Tailwind 4: `cursor-pointer outline-none hover:bg-(--hover) active:bg-(--press)` on the component, not on each use. Tailwind 4 `hover:` already applies only under `@media (hover: hover)`.
  - Panda: `_hover`, `_active`, `outline: "none"`, and `cursor: "pointer"` in the recipe base, and in each variant whose fill differs. A variant with `_hover` but no `_active` is the usual miss.
- Prove the states with `audit-states.mjs` (see "Working method"), not by eye.
- Use `emil-design-eng` motion: short color fades of 120–160ms, no `transition: all`, respect reduced motion. Rows and menu items that the pointer sweeps across get no hover fade; their hover fill switches at once.
- A dialog containing typed text does not close on a backdrop click; require Cancel. An empty dialog may close on any outside click.
- A dialog or menu with a text filter focuses it on open, and only Esc (or ×) closes it. No letter key closes or toggles it while the filter has focus, including the key that opened it; every letter must be searchable.
- **A single click on an index row shows its information in place; leaving the page takes an explicit open.** It selects the row and shows it in the page's inspector or reader column, or in a peek, with the selection in the URL. A page change takes a double click, an Open button or a modifier click; keep real `href`s so those work. The same decision works in every place it appears, through one handler, so no page forces a jump to act. ("An investigatory click is jumping you around, which is not what we want", Nov 2026.) Check: on each list page, a plain click on every kind of row and link leaves `location.pathname` and `?view=` unchanged.
- **No new UI on a single kind of row.** Every row on a list page, whatever it is, selects the same way and shows in the same inspector or reader column. Don't give one row kind its own popover, disclosure or inline expansion; an inspector with no buttons is fine. ("We should avoid inventing new UI on single rows like this", Dec 2026.) Check: click one row of each kind on the page and confirm all of them land in the same pane.
- Text areas auto-size so the full contents are visible.
- Toasts go in a corner, not as a banner.
- A copy action confirms with a subtle animation on the clicked element, not with inserted text.
- Columns revealed progressively (a rail that discloses child lists) get a fixed width each.
- Graphs get an expand control that opens a full-viewport view with drag-to-pan and wheel zoom. Zoom keeps the focal point under the cursor stable, and the view opens fitted to the whole image.
- Save actions clear the previous status or error immediately so stale messages never imply progress.
- Status text uses real names users recognize, not internal IDs.

## Controls and states

Byron called the result of a controls pass with these rules much better than before (Nov 2026). [references/controls-layer.css](references/controls-layer.css) is a copyable template of the tokens and state model.

- Build states as one system. Put one `:root` token block at the top of the stylesheet. Put one "Controls" section at the end that sets every state for every control family. Delete the scattered `:hover`, `:active`, and `:focus` rules that it replaces. Several `:root` blocks in one file mean earlier passes added patches instead of fixing the system.
- Tokens cover color scales and semantic names, type, space, control heights, radius, elevation, durations, and easings. Keep the app's colors. Organize them; don't rebrand.
- Use one state model everywhere:
  - Hover is one step stronger, and only under `@media (hover: hover)`.
  - Press is two steps stronger, in color only. It snaps in at the instant duration. He wants "the subtlest of change on press". By default nothing changes size, shape or position on hover or press. An exception has to be barely noticeable and never shift the control by visible pixels; he called a `scale(0.97)` press "way too much movement" (Dec 2026).
  - Selected uses the accent tint and switches at once. Only hover fades, and not on rows or menu items.
  - Focus is selection. In a list, tree, menu or tab row, arrow keys (and Tab, where it fits) move the selection itself, and Enter acts on what is selected; there is no focus cursor that roams apart from it. Where a control can be focused without a selection model (a lone button, a field), focus uses the control's hover look. A field shows focus by its caret and at most its hover border. Moving focus in code (opening a dialog, returning focus after an edit) must not bring up a ring either. A screen where focus and selection can sit on two different items is a defect.
  - Disabled is 45% opacity with a not-allowed cursor.
- A state must never change a control's size. Selected tabs, tags, segments, and buttons keep the rest font weight, border width, and padding. Bold selection made controls 1–5px wider and reflowed tag rows.
- All controls in one toolbar row share a height token. A segmented control's well is exactly one control height, not the segment height plus padding.
- Every target is at least 24px. Text and icon buttons are 24px tall. Small marks such as checkboxes get a larger hit area from an invisible `::before`.
- Content inside a control follows its state. Key hints, icons, and counts use `currentColor` so they change on hover and press.
- The whole field is the target. A click on a search box's icon or padding focuses the input.
- Style native checkboxes and selects into the system. Never hide a switch's input with `display: none`, because the keyboard can't reach it.
- On touch screens (`@media (hover: none)`), show anything that hover reveals.

## Speed

A click must change the screen in about 100ms. Byron called a 2–3s click "terrible" (Nov 2026). Treat a slow click as an S1 bug, and measure it; do not guess.

- Time click to paint with a script: click, then poll with `setTimeout` until the new content is in the DOM. Do not poll with `requestAnimationFrame`: a background or throttled tab runs it at about 1 frame per second and every click looks like 1s.
- Read long tasks with a `PerformanceObserver` (`longtask`). A slow click with no long task is waiting: on a fetch, a lazy module, or a transition.
- Ignore the first visit to each route in a dev server. It compiles the module (up to several seconds). Measure the second visit.
- Reactive stores are slow to scan. In SolidJS, each read through a store proxy cost about 40x a plain read, so a page that filtered 1,900 items once per row took 900ms. Build lookups (by path, by kind, by parent) in one memo per data change, and read those. The same rule holds for any proxied or observable store.
- Keep a memo from rerunning on unrelated URL changes. Wrap each search param in its own memo, so a new `?sel=` does not regroup the whole list.
- A detail request reads only the files it needs. A server route that loaded every file to rank related items took 475ms per click; reading three folders took 12ms.

## Advanced: page transitions (100x pass)

Byron asked for "buttery smooth" page changes: panes that change width between pages must not "flash" into their new size (Nov 2026). This is a `100x` craft item, not a `10x` one. Do it after the structure is final, because pane names depend on the layout.

- Use the View Transitions API for route changes in a single-page app. Wrap the router's navigation in `document.startViewTransition`.
- Name the stable regions with `view-transition-name`: the nav rail, the list column, and the detail column. Each name must be on one element per page; a duplicate name aborts the transition. Give the same name to the list column on every page (`list`) and to the detail column (`side`), so one grows or shrinks into the other.
- Stop the contents from stretching while a column resizes: on `::view-transition-old/new(<name>)` set `height: 100%; object-fit: none; object-position: left top`, and set `overflow: clip` on the group.
- Keep it short: about 240ms for the group with an ease-out curve, and about 140ms for the old snapshot's fade.
- Animate only a change of path. A query change (selecting a row, a filter, a tab) is not a page change and must stay instant.
- Settle the transition from the router's own location signal (an effect on the pathname). Do not wait for `requestAnimationFrame` inside the update callback: the browser holds frames until the callback ends, so it waits for your timeout on every click. Keep a timeout (about 800ms) only as a cap for a slow page.
- Cover Back and Forward too. A router handles `popstate` itself, so add your own listener when the module loads, before the router adds its own. On a change of path, stop the event and dispatch a copy to the router inside the transition. A capturing listener added later does not run first.
- Skip all of it under `prefers-reduced-motion`, and for clicks with a modifier key, `target="_blank"`, or another origin.
- Prove it with numbers: patch `startViewTransition` to log `updateCallbackDone` and `finished` times, then click through every page and press Back and Forward. The update time is the page's render time; it must not equal your timeout.

## Diagrams

- Never use a radial layout: no onion, sunburst, ring, chord, radial tree or pie for structure. Use rectangles on a grid: a treemap, a table or a matrix. Why: he called an onion layout "terrible" (Dec 2026); angles hide size, and the labels do not fit.
- Prefer wide, left-to-right layouts over tall ones.
- Run the core path as a straight spine down the center.
- Arrows land on node edges, not in the middle of a shape, and avoid crossing.
- Keep decision diamonds close to square with the text inside.
- Do not bake tables or checklists into diagram images.
- Choose a palette for the context instead of fixed hard-coded colors.
- Color accents; it doesn't organize. Use it on the one line, edge or value the reader must notice, and leave groups and sections neutral. Never fill a whole section with color ("we should not color whole sections", November 24).
- When a diagram uses notation you invented (a condensed form, a shorthand), the title or subtitle says so, so nobody hunts for it in the library ("this is not a thing in the library", November 24).
- Group labels must not collide with group borders.
- Titles, subtitles, labels and notes in a diagram meant for others are Byron's prose: run them through `write-byron-voice` before rendering.

### Diagram copy

Byron rewrites generated diagram copy on sight ("that subtitle is just slop"; "no meta commentary or the generation instructions leaking through"). Before the first show, reread the title, subtitle, group titles, legend and box labels as if a teammate wrote them for another teammate:

- **The title names the thing; the subtitle says what you found.** It is the sentence you'd say out loud if someone asked "so what?", not a description of the picture.
- **Never describe the drawing.** No "this diagram shows", no "Diagram 07 shows how they connect", no layout tour ("the happy path first, then the edge cases", "what works up top, where it breaks below"). The layout is visible; say what it means.
- **Never echo the brief.** Words from your instructions don't belong on the page: "takeaway", "at a glance", "overview of", "in Byron's voice", "plain language", "one idea". Neither do task or step IDs on their own, like a title ending "(TASK-0082 W14)".
- **No filler or hedges:** key insights, comprehensive, seamless, robust, leverage, holistic, streamline, crucial; potentially, arguably, essentially, basically.
- **Use his words for the thing.** "Who moves a bug along", not "Every handoff is a gate a human or agent can pass". "Scoring a PR", not "Score a change so reviewers know their posture".

Real rewrites:

- Subtitle "The happy path first, then the three edge cases that break it" became "Uploads from before the change have no owner, and cleanup skips them".
- Title "Every handoff is a gate a human or agent can pass" with subtitle "One process, run by people today and agents more over time" became "Who moves a bug along" with "A person or an agent can do each step, and any handoff can stop for a person".

Where a repo has a diagram copy lint (`npm run lint -- <file.draft>` in some planning repos), it rejects the worst of these (layout narration, the drawing talking about itself, brief leftovers, filler, hedges) in titles, subtitles, group titles and legends. Passing lint is the floor, not the voice pass.

## Polish pass (AI-look tells)

Run this last on any screen an agent built or restyled. A blind eval in 2026-11 restyled five AI-generated screens with five skills. This skill alone beat `unslop`, `impeccable`, `clean-copy` and no skill. Only `make-interfaces-feel-better` edged it, through small detail polish. The other skills lost in the same ways, so check those first.

Never do these while polishing:

- Hide content. Do not collapse "Done" rows, tips or descriptions out of a view that claims to show everything ("All 14").
- Delete real copy because it looks wordy. A welcome line, a row description and a hint that names a consequence all stay. Cut only a caption that restates its label.
- Break mobile. At 390px nothing scrolls sideways, and save buttons, toggles and table actions stay reachable.
- Change the product's words: the headline, the title or the punctuation.
- Add sections, features, stats or claims the screen did not have.

Remove these tells (adapted from `unslop` by Damir Sokolovsky, heydamir.design/unslop, CC BY 4.0):

- Decoration with no job: colored dots on KPI labels, tinted change pills on every number, glows, gradient text, gradient blobs, filled sparklines with end dots.
- Shouting labels: uppercase tracked eyebrows over every section, a "New ·" or "New ✨" badge, emoji in labels.
- Template sections: a fake logo wall, "Loved by 48,000+" claims, three numbered step cards, an italic accent word in the hero.
- Pulsing, floating or shimmering elements that show no state.

Add these details (adapted from `make-interfaces-feel-better` by Jakub Krehel, MIT):

- `font-variant-numeric: tabular-nums` on numbers that change or line up in columns.
- `text-wrap: balance` on headings and `text-wrap: pretty` on body text.
- Concentric radius: outer radius = inner radius + padding.
- Name the properties in a transition. Never `transition: all`.
- Icons beside text match the text's stroke weight, and they use `currentColor` for states.

## Working method

- For open-ended "make it better" requests, use `consider-contrast`: sketch 5–10 directions, then combine the best into one.
- Get the change working end to end in the UI first, then simplify. Prefer the least new code.
- After a fix lands, offer the sweep. Search for the other places the same pattern lives (the same component, class, markup or behavior on other pages) and end with one line naming them and asking whether to fix them all the same way. Byron often asks for this himself ("is this solved across the app in a durable way?"), but he decides when to widen the change, so offer it rather than doing it unasked.
- Verify in the browser at Byron's wide-monitor size before reporting.
- Gate interactive states with a script. Run `node ~/.agents/skills/byron-ui-taste/scripts/audit-states.mjs <url> [<url> ...]` on every screen you changed. It hovers each control with the real mouse and compares computed styles. Per component, it reports: no visible hover (or a weak text-only one), no pointer cursor, no `:active` rule, no visible focus, focus that differs from hover, a native browser focus ring, no keyboard access, a hover or focus that moves layout, and a row-hover control that stays hidden on focus or touch. Each miss has a selector and a hovered screenshot in `tmp/audit-states/`. Exit 0 is the gate. It works on raw CSS, Tailwind, and Panda.
  - Read "NOT CHECKED" first. It lists controls in closed menus, dialogs, and tabs. Open each with `--open '<css>'` (or `--open 'text=Label'`) and run again. A pass does not cover what it did not check.
  - Apply "root cause" lines first. One base rule can fix many misses.
  - "suggested fix" uses the app's own tokens and syntax: CSS rules, Tailwind classes, or a Panda recipe change. Move it into the shared component or the Controls section, look at it, then run again.
  - `--within <css>` checks one region. `--ready <css>` waits for a selector first, for an app that loads or scans (srcly: `--ready '[data-scan-state=ready]'`). The page loads normally; after load, the script blocks non-GET requests and prints them.
- Audit control geometry with `node ~/.agents/skills/byron-ui-taste/scripts/audit-controls.mjs --base <url> --pages /,/list`. It lists targets under 24px, mixed heights in a toolbar row, and selections that change font weight. For a visual check, use the `state-sheet` skill: a contact sheet of every control at rest, on hover, with focus, and pressed.
- Before adding a rule for a selector, search the stylesheet for it. Earlier passes may define the same selector again further down, and the later rule wins. Fix the existing rules in place instead of adding a third.
- Prove a popover with numbers: the next element's `top` is the same before and after open, and `elementFromPoint` inside the popover hits the popover. A screenshot taken too early can miss it.
- Audit scripts must not change data. Block every non-GET request. Release a held mouse button away from the control, so no click fires. A press in an early screenshot run changed real records. After each run, check `git status` for data the app writes.
- Disable transitions before you read computed styles. A style read in mid-transition reports the old value and gives a false miss.
- Before you add a class name, search the stylesheet for it. A generic name (`.rail-row`, `.co-why`) matched list rows elsewhere and picked up their clamp and padding. Prefix new classes per component.
- Prove "no sideways scroll" by measurement on every list page, not only the one in the report: `scrollWidth > clientWidth` on each pane and row, with the longest real values.
- Test a detail pane on at least three records that differ in shape: one with full data, one with only draft data and a failure, and one with almost nothing. Each shape found defects the others hid.
- Test section-link marking by scrolling, not only by clicking. Check that the marked link matches the heading at the top of the view at four or five scroll positions.
