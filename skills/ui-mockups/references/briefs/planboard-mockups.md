# Brief: Planboard mockups page and viewer

Reverse-engineered on 2026-12-23, after the feature shipped and Byron called it "just really, really, really good". Planboard is his planning app. The feature collects every round of mockups for every screen, lets him compare options and takes his feedback. It's described in [Planboard's guide](https://github.com/byronwall/planboard/blob/main/docs/guide.md) under Mockups.

It took four messages and one 5-minute recording: a first message about the problem, four directions, the recording, a build, one correction (wrap, don't scroll sideways), then the 10x and 100x passes. The brief below asks for the same endpoint in one message.

## The brief

> I want mockups to be a first-class thing in Planboard. Today an agent draws a round, the pictures end up in Markdown files, and I can't find them again or tell what changed. Read my last five rounds before you design anything, and use those real pictures in everything you show me.
>
> **How I work.** I think in screens ("the settings page"), and use labels like R2-B only to say which option I mean. A screen goes through rounds: a few options, my feedback, a better round, then it gets built, and sometimes another round after that. When rounds are ready for me, I look at everything at once. Then I go screen by screen and compare its options, then open one up big. I answer by recording my screen and talking, usually one recording for every screen that's waiting. I rarely type, except a short note on one spot in a picture.
>
> **What I want**
>
> 1. **A page for looking.** Every screen from every task, waiting ones first. Each screen is a row that reads in order: round 1's options, what I picked, blended or dropped, the next round, what got built. Show every picture, big enough to make out its structure, and make the waiting round the biggest. Wrap onto more lines, never scroll sideways. Resting on a picture shows it large with its words. No pick or drop buttons here, because I'd never decide from a small picture.
> 2. **A viewer for judging.** Clicking a picture opens it, and it fills the window. At the top it says what changed in this round and what I said about the last one. The options sit side by side with their descriptions above the pictures, so I can read them all at once, and each option's other cases (empty, long names) are small pictures under it. Clicking an option makes it big, with its words beside it so the picture gets the height, and the arrow keys step through the others without the picture moving. Once it's big, clicking a spot leaves a note right there. I can also pick, blend or drop, swap in the option this one came from or today's screen, and open the running mockup.
> 3. **Recordings as feedback.** I attach a Context Recorder session to a round, and it covers the waiting screens it shows. Then draft the request for the next round from it.
> 4. **On the task page, only previews.** They say there are mockups, show what I picked, and open the viewer. I never decide anything there.
>
> **Always.** Whole screens, never a crop. Nothing on screen jumps when I click. Closing something puts me back where I was.
>
> **Storage.** One file per screen with all its rounds, that I, an agent and Planboard can all read. The agents that draw mockups write it, and a check catches their mistakes. Bring in the rounds I already have.
>
> **Leave out.** A separate app, and anything that draws or edits mockups.
>
> **You decide** the layout details, the shortcuts and the file format. Before you build, show me the page and the viewer with my real rounds in them: one version of each, plus a second only where you're torn. After my feedback, build it and run the 10x and 100x passes before I see it.

## Where each decision came from

| Decision | Where it came from | Could it have been in the first message? |
| --- | --- | --- |
| Organized by screen, not by round or question | The agent read five past rounds and saw that he names screens, while the files only had labels like R6-A | Yes. It's how he talks. |
| See everything at once, then compare, then one big | His recording: "I'm going from general to specific" | Yes. It's how he already worked. |
| A recording is the feedback | His recording: "nearly always I prefer providing this kind of all-encompassing feedback just with the screen recording" | Yes. It's his habit, and nobody asked. |
| No deciding from small pictures or on the task page | His recording, on seeing the buttons there | Yes, if asked what each place is for. |
| Keep it in Planboard, no drawing tools | His first message, and a comparison by the agent | It was. |
| Rows of rounds as the main page | Picked from four directions. The agent had recommended a different one | Partly. He knew the job, and recognized the layout when he saw it. |
| Bigger pictures, whole screens, words above them | Reacting to round 1 | Partly. "Never crop" is now a standing rule. The sizes needed eyes on them. |
| Click to make big, then click to leave a note | He liked both, and they needed the same click | No. The conflict only showed once both existed. |
| Open the running mockup | The agent added it. "Ooh, I really like that option" | No. Keep adding one or two of these. |
| One file per screen, with a check | The agent compared three ways to store it | No need. Ask for the outcome and let the agent choose. |
| Wrap instead of scrolling sideways, nothing jumps, closing returns you to your place | A correction and the 10x pass | He shouldn't have to. `byron-ui-taste` already said so. |
| Resting on a picture shows it large, waiting round biggest, cases under each option, swap in the earlier option, words beside the big picture | The 10x pass, using the real thing | Partly. Each one follows from "compare" and "general to specific". |

## What the first message left out

It said what hurt and asked whether the feature should exist. It didn't say **how he goes through a round** or **how he answers one**. The agent filled both gaps with guesses: a typed reply box, and a section on the task page, because he'd once called that "the easiest place for me to review". That was convenience under the old setup, not a design choice. He turned both down.

## Test

Fresh Opus sessions with no tools, skills or history got a brief and described what they'd build. The descriptions were scored against 19 shipped decisions, two runs each.

| Brief | Words | Decisions matched |
| --- | ---: | --- |
| His first message | 466 | 7 of 19, both runs. Small thumbnails of the latest round, typed comments, no recordings |
| This brief | 551 | 19 of 19, both runs |

This shows the brief is read the way it's meant. It doesn't show that someone could have written it on day one, since it was written from the answer. The agent that wrote the brief also did the scoring, and these were descriptions, not builds.

A first draft of the brief lost four things in both runs, and each came back with one clause: the option labels (the draft said he doesn't think in labels, so both readers removed them), the words beside the big picture, the cases under each option, and what changed since the last round.
