# Repeat corrections after "make it amazing" passes

These are follow-ups Byron sent *after* an agent finished a 10x, punch-up, or impeccable pass, gathered from Claude and Codex threads between July and October 2026. Each one cost an extra round trip. Check every after-screenshot against this list before reporting. `byron-ui-taste` holds the general rules, led by its hard rules; check those first. This list is what still slipped through.

## Vertical space and chrome

- [ ] Content starts near the top of the viewport. A site header plus a page header plus a toolbar eats the first screen. Merge them or make them compact. (ticket viewer: "Should not waste vertical space like that.")
- [ ] Action buttons share a row with the title or tabs instead of taking a whole line of their own.
- [ ] Detail and metadata sections are only as tall as their content. A "documents" area sized for ten items when there are usually two is wasted space.
- [ ] Expanded rows and panels add no extra whitespace. Prefer a table over cards, and two lines per item over three.
- [ ] When Byron names a device ("iPad", "single viewport"), the interactive surface fits with no page scroll.

## Noise

- [ ] The header or info section isn't "pilly". Show metadata as plain text, key: value pairs, or icons.
- [ ] There's no stray status dot, and no dots that are misaligned with their text.
- [ ] There's no row of metric tiles across the top unless each tile drives a decision.
- [ ] Tables get no totals, sum, or average rows unless the columns are numbers someone adds up. Generic Markdown tables don't. (expanded table: "That's not going to be helpful for the examples we have here.")
- [ ] Horizontal dividers and rules are kept to a minimum.
- [ ] No blue-on-blue or other low-contrast pairs in a hero or highlighted area.
- [ ] Show keyboard focus on the element being operated on with its hover look. Keep the chart or canvas itself unmarked.
- [ ] Filter pills don't overflow into a horizontal scroll. Use a menu, a popover, or wrapping.
- [ ] No list pane scrolls sideways. Measure `scrollWidth` on every list page with the longest real values. (Nov 2026: one long chip made a whole list scroll.)

## Information architecture

- [ ] Nothing repeats. An account header followed by role headers with the same information means one is redundant, so keep one selectable thing per entity.
- [ ] Navigation lives in visible buttons or tabs that show the active page, not in a popover menu. Show an indicator when an area needs attention, such as items to review.
- [ ] The user never sees raw JSON, internal IDs, or dev or debug copy ("Traveler", coverage tooling, placeholder text). Turn logs and AI activity into a readable timeline.
- [ ] Large inputs collapse once their job is done, so the review or result can take the space.
- [ ] Calculated, derived, or inferred values are marked as such, and the user can inspect them in place.
- [ ] A detail pane's sticky header puts the description directly under the name and the actions at the top right. (Nov 2026: "desc below the company name… interactive things to be top right.")

## Stability and interaction

- [ ] Every interactive element shows a visible hover that keyboard focus shares, a pressed state, and the pointer cursor. No control has a ring. `audit-states.mjs` exits 0 on each changed screen. (Nov 2026, srcly Capabilities rail: file links and toggles had no visible hover, and Tailwind 4 gave every button the arrow cursor. "Table stakes … a MUST HAVE.")

- [ ] Switching views away and back (Charts → Rows → Charts) leaves the layout intact.
- [ ] Opening an overlay, mode, or toggle (for example "show all x-ray moves") doesn't shift the layout.
- [ ] Toggling a filter doesn't move the toolbar or the table. Counts keep room for their widest value, a picker whose label changes has a fixed width, and columns take their width from the unfiltered data. (Dec 2026: a filter toggle shrank "All 134" to "All 6" and slid every control after it. "There should be no layout shift when I toggle a checkbox.")
- [ ] Counts match the rows shown under the filters already set. (Dec 2026: "it says 6, but there's only 3.")
- [ ] A long related-items list is ranked and capped at about 8 with "Show N more", and its per-row detail lives in a hover card. (Dec 2026: "it just goes on and on.")
- [ ] Filtering, brushing, and cross-highlighting still work after the redesign. Test them; don't assume.
- [ ] Clicking to pan or zoom never selects text inside an SVG or canvas.
- [ ] Search highlights the part that matched.
- [ ] Popovers or tables don't close unexpectedly when you select or deselect inside them.
- [ ] Clicking a legend filters the view, and that's disabled when there's only one item.
- [ ] Inspector and sidebar widths that the user can resize are saved.

## Data presentation

- [ ] Dense scatter or point plots don't turn into a black blur. Adjust opacity, size, and binning with the point count.
- [ ] Text is large enough to read at Byron's usual zoom. "The font is small" has come up more than once.
- [ ] Graph and diagram layouts match the viewport's aspect ratio. Wrap long chains into lanes, and avoid needless edge crossings or detours.
- [ ] Status shows up even when zoomed out, through a fill or background color, not only a small badge.

## Finish

- [ ] Everything feels professional and complete. If something looks "sloppy" in a screenshot, it is.
- [ ] Changed pages look consistent with the rest of the app, using the same shell, tokens, and component patterns.
- [ ] The examples or demo data show off the new UI.
