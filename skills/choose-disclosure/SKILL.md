---
name: choose-disclosure
description: Choose or review how a web app reveals information, actions and forms. Use for tooltip vs hover card vs popover, inline editing, menus and pickers, drawers, panels, sheets, modal confirmations and when to give a task its own page. Use when the interaction is in question, not for visual styling alone.
---

# Choose a disclosure

Finish “While I ___, I still need to see ___ and use ___.” Name the object, the next action and what closing would lose. Pick the smallest surface that keeps the evidence visible, the next target usable and unfinished work safe.

## First guess

| User intent | Start with | Change when |
|---|---|---|
| Decide, compare, understand a consequence or fix an error | Visible label, column, hint or local error | Only occasional readers need extra explanation. Offer labeled Details or a help button. |
| Do a frequent reversible action | Direct button or toggle with local feedback and real undo | Inputs or consequences need review before commitment. |
| Learn a shortcut or icon meaning | Optional plain-text tooltip on hover and focus | Essential meaning belongs on screen. Give the control its own accessible name. Avoid title as the help mechanism. |
| Recognize a linked entity | Optional hover card with new facts | For links, copying or sustained reading, offer explicit entry to a stable popover. Preserve the original link. |
| Choose a verb | Menu of secondary commands | Keep the main action directly available. A form needs ordinary field navigation. |
| Choose a field value | Radios, select or searchable combobox | Previewing choices must leave the saved value intact until acceptance. |
| Correct an independent value | Visible edit affordance and in-place field | Group values that must validate and save together. |
| Complete a short local action | Click popover beside the object, with room for errors | If the anchor can vanish or the user needs nearby rows, reserve a pane. |
| Review many objects or consult the list while editing | Persistent nonmodal inspector beside the list | For simultaneous comparison, pin a reference or add columns. |
| Work on one object with more space | Drawer, or bottom sheet on touch | A blocking backdrop makes it modal. Keep the background usable when needed. |
| Make a consequential decision that must stand alone | Short named modal with safe exit | Let the user inspect scope first. Prefer undo when it reverses all consequences. |
| Resume, branch, write at length or review a submission | Dedicated workspace with saved state and exact return | Keep routine corrections where the value appears. |

## Resolve close calls

- Treat placement, persistence and blocking separately. A side drawer can block the list. A URL can restore an inspector. Never choose by field count.
- Test the longest error with the keyboard open. A small popover covering the one fact needed to decide is too costly. Try another placement, then a reserved pane or full view.
- Share Add and Edit fields, constraints and feedback. Let defaults, required context and submit verbs differ. Adding an existing item may need only a picker.
- Keep direct edits discoverable. Show pending, saved and failed states locally. Preserve failed input. Enter can save a single line. Keep newlines in notes.
- Protect drafts across outside click, Escape, row changes and Back. Preserve work or offer explicit discard. Never strand the user. Restore focus to the opener or a logical neighbor.
- A tooltip contains no actions. Keep hover content reachable across the gap, persistent while in use and dismissible. Give touch and keyboard users an explicit path. Do not close on trigger blur as focus enters the card.
- For a modal, move focus inside, contain Tab, make the background inert and support Escape. Favor the safe action for irreversible decisions. Avoid nested dialogs.
- Confirm routine success locally. A toast can supplement feedback. Keep required recovery available after it expires.

## Apply Byron’s preferences

Prefer stable rows, reserved space, dense summaries, exact return points and editing in place. When using byron-ui-taste, flag any hard-rule conflict explicitly. Try a compatible design first.

- Show the trigger on touch. Keep optional previews closed until requested.
- Let selection follow focus only for cheap, safe single previews. Show keyboard focus with the hover look and no ring. Keep it distinct from checked items and committed values that must stay put.
- Keep hover timing a local tuning choice. Evidence for 300–500 ms concerns desktop navigation menus. Never delay explicit activation for that timer.

For recommendations, give the default, why it fits, what would change it and one realistic failure test. During implementation, check keyboard, touch, zoom, edge placement, failure and returning to the next object. Report only checks actually run.

For evidence, counterexamples and the UI taste comparison, read `~/Projects/planning/tasks/TASK-0176/disclosure-guide.md` when available.
