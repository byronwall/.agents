# Proposal one-pagers

A proposal one-pager pitches a body of work to teammates before it starts: an epic, a refactor, a redesign, a migration. It says what we think we should do, where the big unproven areas are, roughly what it takes, and where we can stop and still come out ahead. It isn't literally one page. It conveys the big picture and leaves the micro to the research, intent and plan documents, which are shared separately and show that the work is feasible.

Start from [../template/proposal.html](../template/proposal.html), not `page.html`. It holds this structure, the stop-after control and the before/after frames. Everything in SKILL.md about tokens, tables, the viewer, copy and checking still applies.

## Structure

1. **Header.** Eyebrow with the tracker key, epic name, owner and date. A short `h1` naming the outcome. A two-sentence lede: what the code does today, then what we want to change it into. A facts row about the work only, two or three items such as "7 milestones, about 10 PRs" and "the first 4 stand on their own". Then one muted line: "The research, intent and full implementation plan are shared separately."
2. **The proposal.** One table, Piece / What it does / Replaces, four to six rows of one sentence each.
3. **Today.** For a refactor, frame it for developers: the code is hard to change because nothing is separated. Lead with the owner's own words when there's a quote. Then three to five bullets of concrete consequences, and one or two Before diagrams.
4. **Proposed shape.** Before/after diagram pairs and their captions, nothing else. No table, no walkthrough.
5. **Phases, safe wins and unproven bets.** The stop-after control, the milestone spine (Confidence is Safe win or Unproven, plus a rough size), the milestone diagram, and an Unproven table of Bet / Where / If it doesn't hold.
6. **Done when.** Measure / Today / Target / Moves in. Each measure is behaviour someone can check on a running system ("loading the admin page makes no request to X", "a browser's settings carry no key"), not a static count of code (lines, files, instruments). Use a code count only when shrinking the code is itself the goal, such as a performance or bundle-size budget. A target that isn't picked yet says where it will come from ("from baseline").
7. **What it leaves behind.** What / Kind / Next move, with Gap and Future work.

## Rules

- **No interactivity beyond the stop-after control, the milestone rows and the diagram viewer.** No scenario pickers, tabs or toggles. A case that matters goes in one static table, or it stays out.
- **No asks section.** A proposal doesn't list the decisions you want the team to sign off on, and it doesn't single out specific settled calls. Those belong in the plan.
- **Check the premise against the running system, not only the code.** A path that exists in code may carry nothing in production (an exporter no instance enables). Before calling something "live", look at what the config or the owner says is actually sent, and say which you checked.
- **Don't claim an absence you can't check** ("nobody watches these"). Say it can't easily be confirmed, or make it an open question.
- **Each number appears once.** The header facts describe the work, not the problem. Problem metrics live in Done when, or in the diagrams. A statistic repeated across the header, Today and a table reads as padding.
- **Keep the body near 650 words.** Cut words that describe the page ("in order", "Pick a case to see…"), meta lines and restated captions. Captions are a bold name and at most ten words.
- **Headings say what the part holds:** "Today", "Proposed shape", "Done when". The `h1` can be a phrase.
- **Run the polish pass** from `write-byron-voice` over every line before the first publish.
- **Before and after are framed strictly.** Every Before diagram has a red frame and a red Before tag. Every After diagram has a blue frame and a blue After tag. A drawing of both gets a neutral "Before and after" tag. Pairs keep their tags visible as well as the pair header.
- **Ground references sparingly.** A PR number or ticket key appears only where a reader acts on it (a gap to close, a PR to land first), and it carries its few words.

## Building from a task one-pager instead of the sleuth documents

Sometimes the proposal starts from one planning one-pager (inventory, slices, risks, open questions, a voiceover section) rather than separate research, intent and plan documents. The structure stays the same; map the source onto it:

- The inventory becomes proposal rows named by piece ("Admin page without metrics"), never by file. File lists stay in the source.
- The problem section becomes Today. A slice whose only job is a proof folds into the first milestone's first "What changes" line. An ops step with no code becomes its own milestone with `size:"no PR"`.
- Risks become Unproven bets. Open questions become Gap rows in What it leaves behind, or the open-choice part below. The voiceover and dated revision notes stay out.
- The muted line under the facts names what is shared separately, the one-pager itself when that's all there is.
- Planning-workspace IDs (`TASK-NNNN`, `W1.2` steps) never appear; say what the thing is in words ("until the fleet view reads health from traces").
- Write the draftably sources into the task's `diagrams/` folder so they are durable and linted, then render them into `site/d/`.

## One open choice

When the work has a real fork the team must pick (keep or remove a feature), give it its own part between Proposed shape and Phases, named for the subject ("Session replay"). It holds three or four evidence bullets and one static table of Option / What we keep / What it costs, plus one column for a constraint that differs per option (another cloud, a customer). List the options in a neutral order with no recommendation. The milestone diagram shows the choice as an amber gate node before the milestones that wait on it, and the header facts say how many milestones don't wait. This is not an asks section: it is the one decision without which the plan can't be drawn.

## Removal proposals

When the work deletes a system, the Replaces column names what goes, every Done when row says what stops happening on a running system, and a drawing that shows today with dashed "after the move" edges is tagged neutral "Before and after", not Before.

## When to offer options first

When Byron hasn't said how to present the proposal, the default is this structure. Write a short options note first only when the audience or the premise is unclear (a decision memo for an approver, a user-facing pitch). His first pick for an engineering refactor was this hybrid: proposal table, today in developer terms, before/after pairs, phases with stop-after, done-when metrics.
