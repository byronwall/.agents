# Briefs that land

A good brief describes **how the person works**, says **what each place is for**, and leaves the drawing to the agent. Most rounds of rework come from a habit nobody asked about, not from a missing feature.

## Representative briefs

Read the closest one before you write or ask for a brief. Each has the brief, where every decision came from, and what the first message left out.

| Brief | Kind of feature | What it teaches |
| --- | --- | --- |
| [Planboard mockups](briefs/planboard-mockups.md) | A page for browsing plus a viewer for comparing and giving feedback | Ask how he goes through the work and how he answers, and separate places for looking from places for deciding |

## What a brief settles

| Part | What to say | What happens without it |
| --- | --- | --- |
| Problem | What goes wrong today, with a real example to read | A generic version of the feature |
| How I work | The last time you did this, step by step, and how you gave your answer | The agent invents a workflow. This is the most expensive gap |
| Things | What the items are called, how they nest, and how one leads to the next | The page is organized around the wrong thing |
| Places | Each page or panel, what it's **for**, and what you'd never do there | Buttons everywhere, and decisions in the wrong place |
| Moves | What a click does at each level, and the way back | Each screen works and the path between them doesn't |
| Always and never | The few rules that would make you reject it | A correction round |
| Left out | What it should not become | Extra features to remove |
| Open | What you're unsure about | Options drawn for things already settled |
| When to show me | Before the build, after it, after polish | You find the rough edges yourself |

Leave out sizes, shortcuts, file formats and anything `byron-ui-taste` already covers. Ask for the outcome.

## Getting one from a rough message

Byron usually starts with a voice-over about the problem. Don't send him this table to fill in.

1. Fill in every part you can from his message, his past rounds and the app. Mark each guess.
2. Ask only about the gaps, in one plain numbered list he can answer by voice. These two matter most:
   - "Walk me through the last time you did this. What did you open, what did you look at first, and what did you do next?"
   - "When you've made up your mind, how do you say so?"

   Then, where it's still unclear: "Which of these places is for looking, and which is for deciding?", "What would make you reject this on sight?" and "What are you unsure about?"
3. Write the brief back in his voice, under about 600 words, at the top of the round. If he said to go ahead without questions, draw from it and list the guesses beside the mockups.
4. Draw one version of what the brief settles, and options only for what's open. If the main layout is open, that's a full breadth round.

Traps:

- **An old workaround isn't a requirement.** "The easiest place for me to review" described the setup he had. Ask what he'd do if it weren't there.
- **A "not" gets read literally.** A draft that said he thinks in screens, "not in labels", made both test readers delete the labels. Say what the thing is still for.
- **Leave room for one or two surprises.** Some of the best parts were never asked for.

## Checking an important brief

Give it to two fresh sessions that have no tools or history, and ask each to describe what it would build and mark its guesses. Where both miss the same thing, the brief is missing a line. Where they disagree, decide it or list it as open. This takes a couple of minutes, much less than a round.

## Adding one

When Byron calls a mocked feature a win, write its brief here:

1. List the shipped decisions, and trace each to the message, recording, comparison or polish pass it came from.
2. Write the brief that would have asked for them, as he'd say it.
3. Sort the decisions: he knew it already, a standing rule covered it, or it took seeing it. Only the first kind belongs in the next first message. Take the second kind back to the skill that missed it.
4. Check it as above, against the list from step 1, and fix what both readers miss.
5. Save it as `briefs/<app>-<feature>.md` and add a row to the table.

This repository is public. A brief about work stays in the workspace's local overlay, with no trace of it here.
