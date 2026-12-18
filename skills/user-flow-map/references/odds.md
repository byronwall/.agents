# Where the step odds come from

The `p` table in [SKILL.md](../SKILL.md) ("Odds are estimates") is a prior, not a measurement. This file holds what it rests on, what the evidence can't support, and how to replace a prior with a measured figure. The figures are for a **read-in person**: someone who uses the app regularly and has been told about each feature once, judged on what the screen offers.

## The short version

- **No published table maps a kind of step to a success probability.** The literature has methods that flag problems (Cognitive Walkthrough, CWW), models of which link people pick (information scent, SNIF-ACT), time models that say nothing about success (KLM, GOMS, CogTool, Fitts's and Hick's laws), and a few task-level and first-click benchmarks. Any per-step table is an informed prior.
- **Whether a hidden feature gets used depends on whether the person has been told about it.** People don't drift from menus to shortcuts with experience, and a cue or a small cost on the old way is what moves them. So a hidden step's odds turn on one fact, `told`, not on a fixed ceiling.
- **Errors are correlated.** After a wrong first click about 46% of people still finish, against about 87% after a right one. Multiplying steps overstates the damage of one bad step and ignores recovery.

## Anchors

| Finding | Source | Strength |
| --- | --- | --- |
| Average usability-test task completion is 78%; above 92% is the top quarter. Whole tasks, mostly new or mixed participants, not a per-step rate | Sauro, MeasuringU benchmark of about 1,100 tasks in 115 tests (2011) | Good, as a task-level sanity check |
| A right first click leads to about 87% task success, a wrong one to about 46% | First-click testing credited to Bob Bailey and Cari Wolfson, relayed by [MeasuringU](https://measuringu.com/first-click/) | Widely cited; primary write-up not found; measured on websites |
| How well a label matches the person's words (information scent) drives which link they pick | Blackmon, Polson, Kitajima and Lewis, CWW (CHI 2002, CHI 2005); Fu and Pirolli, SNIF-ACT (*Human-Computer Interaction*, 2007) | Moderate on direction; no calibrated rates |
| Cognitive Walkthrough asks, per step: will people try for the right effect, notice the action, connect it to the effect, and see progress | Wharton, Rieman, Lewis and Polson (1994) | A method, pass or fail; validity contested (Gray and Salzman, 1998) |
| People don't move from menus and toolbars to shortcuts with experience, though shortcuts are faster | Lane, Napier, Peres and Sandor, *International Journal of Human-Computer Interaction* 18(2), 2005 | Moderate; direction clear |
| Hotkeys are hard to learn; a cue or a small delay on the menu path speeds the switch | Grossman, Dragicevic and Balakrishnan, CHI 2007 | Strong in the lab; size in the field unknown |
| People stay with a way that works rather than learn a better one | Carroll and Rosson, "paradox of the active user" (1987) | Qualitative |
| Hidden navigation is found less, and later, than visible navigation | Nielsen Norman Group, hamburger-menu testing | Moderate |
| About 57% of viewing time falls above the fold, about 74% in the first two screens | Nielsen Norman Group eye-tracking (2018, 120 people) | Solid for attention; success is extrapolated |
| Hover-only controls are hard to find again | W3C WCAG guidance on visible controls | Qualitative |
| Gesture and swipe controls are known unevenly by new users | Small mobile studies | Weak |
| Command palettes: no study found | GitHub planned to remove its command palette preview for low use, then kept it after feedback (2025 changelog) | Anecdote |

## How each row of the table is anchored

| Kind of step | `p` | Anchor |
| --- | --- | --- |
| Type a name into a visible box and pick the suggestion; a visible control in the person's words | 0.95 | Visible, labelled in their words; above the 87% first-click figure, which was measured on new users |
| A control in a side column, a menu, a subtype list, or a secondary button | 0.85 | NN/g on less visible navigation; a regular user knows where it lives |
| A control whose label isn't in the person's words | 0.65 | Scent models; bounded below by the 46% after a wrong first click |
| A target in a block that may sit below the fold | 0.85 | NN/g viewing time; a regular user knows to scroll |
| A visible mark that opens something, told about once | 0.85 | A known control with a signifier; extrapolated |
| A keyboard shortcut the person knows | 0.9 | Knowing isn't using (Lane 2005), so not 1.0 |
| A keyboard shortcut never shown, with no hint | 0.2 | Lane 2005; Grossman 2007 |
| Hover, right-click, drag or an unmarked value, done before | 0.7 | Weak: WCAG note, gesture studies |
| Hover, right-click, drag or an unmarked value, never shown | 0.4 | Bottom of the same range |
| A labelled button; asking the in-app agent in their own words | 0.9 | Extrapolated; the agent's correctness is its own step |
| Read a labelled value | 0.97 | No source |
| Interpret a trace, ranked list or breakdown; read a chart for a trend | 0.85; 0.8 | No source |
| Tally more than five rows by hand | 0.05 or less | Whether anyone would do it, not skill |
| The agent's answer is right | From an eval | Several runs of the exact question, never one run |

## Moving to a new feature

P(uses it) = P(aware) × P(chooses it over the way they already know). Lane 2005 and Grossman 2007 say both start low. Awareness rises with a hint on screen, a launch note or training; choosing rises when the old way costs more or the new one is visibly shorter. Neither term has a published number. Measure them from product events after a launch (saw the hint, used the feature) and record them in a step's `uptake` with `source` naming the events. Until then, a proposed feature counts as told only if the plan includes the hint or the teaching that makes it known.

## What the evidence can't support

- Per-step success rates for any kind of step except the first-click pair.
- Any figure for discovering hover, right-click, command palettes, coach marks or release notes.
- Recovery rates beyond "about half still finish after a wrong first click".
- Treating steps as independent.
- Carrying the 87% and 46% from websites to an application without checking.

## How to calibrate

Run first-click tests on the steps that carry the most lost odds, and tree tests on navigation labels. Overwrite the prior with what they show, and name the test in the step's `why`.
