# Dense, interactive data apps

Load this for any screen with linked records, tables or charts that a person explores over several clicks: a record page, an explorer, a dashboard, an inspector, a map with a side panel. The hard rules in `SKILL.md` still apply, and an app's explicit choices win over both. This file says how depth, space and context work on top of them.

The aim: a lot of information and little ink. Byron rarely objects to the amount on screen. He objects when he can't tell what he's looking at, when a click costs him his place, and when space goes to things that tell him nothing.

Distilled from 37 screen recordings and his notes on mockup rounds, October to December 2026. Quotes are his, with filler words trimmed.

## Plan the depth before the layout

First settle the app's signals (see "Name the app's signals first" in `SKILL.md`). Then write these down for the screen, and draw it:

1. What does the page answer first, in one line?
2. What does a first click on each kind of thing show, and where?
3. What does the hover card before that click preview?
4. What takes him to another page, and what does Back restore?
5. What is the deepest thing here, and which full surface holds it?
6. Before anything is selected, where does he start, and what does the inspector show?

### Each step previews the next and adds something

Rest, hover card, selection, full page. Each step shows more than the one before it.

- Every link that leaves the page has a hover card with the most useful part of what's behind it. ("Basically anything that's gonna jump you somewhere should give you a hover card", Dec 2026; "they should show you the thing that you're about to show if you were to click even more".)
- A card that repeats its row is a miss. Add the definition, the one-line summary, the arithmetic or the top few parts.
- Clicking selects: it marks the thing, shows its detail, and highlights its path or its rows. Going to it is a separate act (a double click, a chevron, an Open button). The chevron expands; the row selects.
- Skip a step that offers one choice. When a list has one item, open it. Use cards as selectors only when there are several real answers.

### One floating layer, never a stack

A hover card or popover never opens another one, and a dialog never opens a dialog. ("Stacking a bunch of click click click things… just does not work. It frustrates the user immediately… they misclick and it goes away", Dec 2026.)

- Anything with levels of its own (how a number is calculated, what depends on what, a comparison of records) gets a full canvas or page, with the levels laid out side by side and real values in them. He called that version of a trace "exceptional" and the stacked-card version of the same trace "terrible".
- Don't squeeze the deep thing into a side panel or an inspector tab. "You can't get a meaningful view in that narrow viewport." The panel holds facts about the selection and a way to open the canvas.
- On a canvas, a node expands in place without moving the view, and selecting one highlights its path.
- There is no set number of levels to show at once. Decide by whether he can see where to start:
  - The whole thing fits and reads well (one complete calculation): show all of it.
  - Each level offers a choice: show one level, and reveal the next as he picks. Expanding every branch hides the entry point.
  - It's too big to read whole but the context matters: show it all, and open zoomed to the part in focus.
  - Never open on dozens of connected things with no clear entry point.

### Where each kind of detail opens

| What opens | Where |
| --- | --- |
| An explanation: a formula, why a value is blank, what a term means | Hover card |
| The prose behind the answer he picked | In place, in space the selector already owns |
| The rest of a long table or list ("Show all") | A popover or dialog over the page. Never expand a table in the page |
| A record, report or document from an index | The inspector or reader column beside the list |
| Something with levels of its own | A full canvas |
| A different job (checking the data against exploring it) | Its own page |

Check: open each one and measure. Nothing outside the opened thing moves, and the control that opened it closes it from the same spot. ("I have to go find it just to undo it.")

## Spend the space

### Use the width, don't fill it

Wide-and-empty is as bad as cramped. ("We're not using the space well. We're just filling it, things are wide and then they're impossible to read", Dec 2026.)

- Cap every table at the sum of its columns' real widths, every chart at the width its marks need, and prose at a reading width. The eye should not cross a gap to match a name to its value.
- Spend the width that's left on a second column of related content, not on stretching the first. Height is scarce and width isn't.
- Put what he needs next near the left edge or near his last click. A link at the far right of a wide header doesn't get seen.
- Give each side a job. Filters, commentary and what matters most go in a rail on the left that stays put while he scrolls. Facts about the selection, and anything opened to read, go on the right.
- An inspector that is always visible is never blank. With nothing selected, it gives a short overview of the page and places to start, and clicking one fills it with that selection. ("A truly empty inspector is just a waste", Dec 2026.) If that overview isn't useful, fix the content; don't remove the inspector.
- A gutter that holds only a number is wasted.
- Check at 1600 and 2400 wide: no table or chart has a gap wider than its widest column.

### Lead with the answer; the table is a step away

- Open with one line that says what matters ("X leads, with 40% of revenue"), ranked. A good line makes him want to click it.
- A table that supports a chart or an answer opens on request. A table beside the chart that shows the same numbers is spent space.
- The exception is a page whose job is the list. There the list takes most of the page, and the breakdowns above it shrink to thin strips.

### A small chart is the control

- Use compact bars or strips as selectors: each row is a label, a strip and one line of text, and a click drives the list or detail. ("I also really LOVE how C uses the horizontal charts as selectors for the table below.")
- Name the top few marks on or under the chart, and keep the rest for hover or "see all". Nobody should have to click a bar to learn its name.
- Sort it, say what the axis or unit is, and use one unit across bars that sit together. Bars with a negative side center on zero.
- Drop a chart that can't be read at its size, and one that draws a single number. ("We don't really need a bar to convey 85%.")

### Every mark earns its ink

Ask of each count, rule, label and icon: does it support something useful, is this the best place for it, does it repeat something? The usual cuts:

- Counts nobody acts on, repeated on every row. A count that shows which thing is big or needs attention stays.
- Divider lines between rows and sections, and underlines that mark every link.
- Comma-separated dumps. List the items as links, or leave them out.
- Labels for the obvious, a second copy of a button, a summary that restates the line above it, inline keyboard hints, a tall legend.
- A long reason in place of a blank value. Show the dash and a small mark, and put the reason in a hover card.

Don't cut the other way: names and values stay large and readable, and a record's name outranks the label of its type. One dense line beats two, unless the second line saves an identifier from being cut.

## Say what he's looking at

The top of every record, list and derived table answers four questions, and stays there while he scrolls:

1. **What kind of thing is this?** Name the type beside the record's name.
2. **How did I get here?** A trail with the list he came from, his position in it, and previous and next. Each part is a link. Every route to the page has one, even when the source is only "all".
3. **What's filtered?** Show each filter with its own remove control. After a jump from a filtered place, say whether the filter still applies. ("Am I looking only at items that are filtered…? We need to make that abundantly clear.")
4. **Where do the numbers come from?** One click from any derived table or value to the query or formula behind it. A panel that ignores the page's filter says so.

Check: open the same page from three different places, and answer all four from the screen alone.

## Hover

- Hover content opens near the mouse, because that's where he's looking: "if you're going to pop up content anywhere else, it's just not going to get seen" (Dec 2026). Never pin it to a corner of the chart. When it has to stand off from its mark, join them with a faint line.
- By default it stays where it opened. It follows the mouse only when the surface under it is large and he moves the mouse across it to show what he's looking at, such as a big treemap or a wide plot.
- A card opens beside its subject and never covers the value it explains.
- He can move onto a card, select its text and click its links. One hover layer at a time, never a tooltip and a card.
- Hover may light up the same item in a linked view (list and map, step and graph). It doesn't restyle related items around the page: "it's just confusing to have a bunch of stuff changing all the time."

## Everything with a name is alive

- A record, source or reference shown anywhere is a link to that thing. Plain text means there's nothing behind it.
- Every column of a data table sorts over the whole set, not the loaded rows. The third click returns the original order.
- A thing that looks clickable does something.

## Hold the frame

- Stepping to the next record keeps every section in its place and swaps the contents. An empty section keeps its spot.
- Motion is for showing where something came from or went back to: a record slides out of its group and folds back in. Never move the item under the pointer, and don't zoom or recenter on an ordinary click.
- While loading, show the names, headings and sections already known, in their final places, and say what is loading.

## Color

- Selection has one color, and nothing else on the screen uses it. The app's guide says which, along with the color for "needs a look".
- A category keeps its color across every chart on the page. Two charts never share a color for different things.
- Everything that is neither selected nor a named category is gray.
