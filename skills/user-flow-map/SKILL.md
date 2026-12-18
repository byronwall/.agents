---
name: user-flow-map
description: "Map an app's surfaces and the moves between them, then walk a named person through a job today versus with a proposed change: steps, verbs, estimated odds, wrong turns, gaps. YAML in, static viewer out. Use to prototype a flow, explain an app, or show a PR's before and after."
---

# User flow map

A user flow map is one YAML file that says what an app contains (its surfaces), how they connect (transitions), and, when it's worth it, how a specific person with a specific question gets to the answer today and with a proposed change. `shell/render.mjs` turns the YAML into a static folder: a pan-and-zoom graph drawn by draftably, hover cards, and a side panel that walks each scenario step by step with odds. The schema (v0) is shared with srcly's user flow map view; [references/schema.md](references/schema.md) has every field.

**srcly owns the journey-authoring rules.** The odds table, the step fields (`hidden`, `told`, `uptake`, `outcome`, `cite`) and the check rules land first in srcly's [`skills/srcly-journeys/SKILL.md`](https://github.com/byronwall/srcly/blob/main/skills/srcly-journeys/SKILL.md) and [`docs/journeys/README.md`](https://github.com/byronwall/srcly/blob/main/docs/journeys/README.md). Use the `srcly-journeys` skill to write a map that srcly checks and keeps; this skill follows srcly and does not run ahead of it. When the two disagree, srcly is right.

Agents write maps; people read them. A map is fast enough to make on the spot and throw away, and fit to keep in a repo as durable docs.

## When to reach for it

- **Prototyping a flow.** Before building, draw the surfaces that exist, add the proposed ones dashed, and walk the job both ways. Pairs with the `software-design-sleuth` process: the shape step's "primary flow" becomes a scenario, and its proposals become a proposed path with `adds` notes.
- **Explaining an app.** A graph-only map of every screen and the clicks between them is the fastest "how does this thing work" for a new reader.
- **A PR's before and after.** One scenario, a path for main today and a proposed path for the branch; the step counts and odds say what the PR buys. Link the rendered folder or screenshot from the PR description.
- **Usability reasoning.** Where does a first-time person stall, scroll past the fold, or type into the wrong box? Low-odds steps and wrong turns say so.

Not for call graphs (srcly flows), data lineage, or architecture boxes (use `draftably` directly).

## Three layers, each useful alone

1. **The map.** `surfaces`, `groups`, `transitions`. Renders as the graph plus a surfaces list and a card per surface. Start here when documenting how an app works. An agent should write this layer in one sitting from the code: routes, nav, dialogs, popovers.
2. **Plus one scenario.** A named person, their question, the story, expected values, and one path of steps. The path lights on the graph with numbered badges; the panel lists each step with verbs, what they see, and odds.
3. **Plus a proposed alternative.** Proposed surfaces and transitions (drawn dashed violet), a `proposed` path whose steps say what each one `adds`, wrong turns, gaps. The panel shows both paths' step counts and odds side by side, and the chance at least one lands before and after.

Scenario first is fine too ("can a person do X?"): write the scenario's surfaces and transitions only, and grow the map later.

## Render

```bash
cd ~/.agents/skills/user-flow-map/shell && npm install   # once: the yaml parser (falls back to macOS Ruby if skipped)
node ~/.agents/skills/user-flow-map/shell/render.mjs path/to/map.yaml /tmp/my-map
```

The out-dir gets `index.html`, `viewer.css`, `viewer.js`, `map.js` (data plus the graph SVG, so it opens from `file://`), `map.json`, `graph.draft` (the generated drawing source) and `assets/` (every referenced picture, copied in so the folder stands alone). Errors (an unknown surface, a bad `p`, an undeclared path kind) stop the render and say where; warnings (unknown verb, a missing picture, a today path stepping onto a proposed surface) print and continue.

Write YAML that strict YAML 1.1 parsers read the same way: srcly uses PyYAML. Inside `{…}` or `[…]`, quote any string holding `?`, `:`, `#` or a comma (`{q: "What did they spend?"}`), and quote `yes`, `no`, `on`, `off` and dates meant as text. The render command checks with Ruby's parser (also YAML 1.1) and warns when the file fails or reads differently.

While iterating, run `render.mjs … --watch` and serve the folder; the page redraws in place, keeping zoom, when the YAML is saved:

```bash
python3 -m http.server 8760 --directory /tmp/my-map
```

Check the result in the browser (built-in browser pane): no console errors, every scenario's path lights, hover cards read well. For a durable map, commit the YAML, not the rendered folder.

## Authoring rules

Distilled from the hand-built map this skill generalizes: about twenty screens, eight scenarios, and step pictures from the running app.

### Surfaces and groups

- A surface is anything a person looks at and acts in: a page, a panel always on screen (sidebar, ask box), a dialog, a popover, a menu, an overlay. Split a page into two surfaces when it has tabs or modes a person must switch between to find something (a record page's Activity and Settings tabs).
- Ids are short snake_case (`record`, `p_search`). Prefix proposed ones `p_` so YAML readers see them at a glance.
- `title` is the name a user would say. `summary` is the one muted line under it on the graph (what's on it, 3–6 words each, comma-separated). `controls` lists what a person can press or read there, in screen order, in the app's own words. `note` holds the surprise: what it doesn't do, where people go wrong, what changed recently.
- `groups` are regions of the app (on every screen, where you land, records, answers), not code modules. Five or fewer. Groups draw neutral; color is saved for proposed.
- `files` and `capability` are optional, for durable maps that a freshness check will watch. Don't add them to throwaway maps.

### Transitions

- One transition per distinct way to move, labeled with what the person does: `click a row`, `Cmd-K`, `Enter`, `entity pill`. Two ways between the same pair are two transitions.
- Only moves a person makes. Redirects, background loads and API calls don't belong.
- `status: proposed` for a move that doesn't exist yet. A transition touching a proposed surface is proposed automatically.
- The viewer draws moves no scenario step takes in orange with a count. That count is a coverage hint, not a target.

### Scenarios

- `who` is a named role with a stake ("The finance lead closing the month, who has to explain every late payment to the CFO on Monday"), not "a user". `question` is in their words. `story` says what they know, what they've noticed, and when the scenario counts as done.
- `expect` holds the expected (golden) values as prose: `value` (what they should end up saying), `where` (where it shows), `means` (why it's right, or why a blank is fine). They describe what should happen so a reader can see where a path falls short. Never write them as assertions; never wire them to tickets or PRs.
- Use real figures from the app's data when you have them, and say in `context` that they come from a particular seed and will change.

### Paths and modalities

- `modalities` lists the path kinds this app has: `click` for most apps, plus `agent` when the app has an in-app assistant, or anything else the app offers (`keyboard`, `cli`). None is canonical; neither is required. `proposed` is always available.
- One path per way a person would actually try. A scenario usually has one `click` path, one `agent` path when the app has one, and one `proposed` path.
- Each step names `at` (the surface it ends on), `verbs`, `do` (the object of the verbs, so it reads "Click · Customer in the sidebar"), `see` (what's on screen after), `p`, and `why` (the reason for the estimate).
- `via` lists surfaces passed through inside one step ("Invoices in the sidebar" passes `sidebar` on the way to `invoice_list`), so the graph lights the move without inventing a step.
- Make each scroll its own step with the `Scroll` verb when the target starts below the fold or inside a box that scrolls on its own: nothing tells a newcomer to scroll, and that's where paths die.

### Verbs

Every step starts with one or two verbs, so it's clear whether the person acts in the app, reads, or thinks. The default list (in `render.mjs`):

| Kind | Verbs |
| --- | --- |
| act | Click, Type, Drag, Hover, Scroll |
| ask | Ask (writes to an in-app agent) |
| read | Read, Scan |
| think | Recall, Work out, Decide |

A map extends it under `verbs:` (`Step: "Move to the next record with ] or ["`) or rewords one for the app (`Ask: "Type a question into the assistant panel and send it."`). Think-verbs are the expensive ones: a step that needs `Recall` or `Work out` is a step the app could do for them.

### Odds are estimates

This section mirrors srcly's odds table ([docs/journeys/README.md](https://github.com/byronwall/srcly/blob/main/docs/journeys/README.md), "Odds"). Change it there first.


- `p` is the estimated chance that a **read-in person** picks the right option at that step: someone who uses the app regularly and has been told about each feature once, judged on what the screen offers. That's who uses an app most of the time, so it's the main figure on every path, today's and proposed alike. Label it an estimate everywhere; the viewer multiplies a path's steps and says so.
- Leave `p` out rather than invent one; the viewer shows "—" and skips the path's product.
- No published table maps a kind of step to a success rate. The table below is a prior built from the research in [references/odds.md](references/odds.md). First-click tests and tree tests on real people beat it: when you have one, use its figure and name it in `why`.

| Kind of step | `p` | Research range |
| --- | --- | --- |
| Type a name into a visible box and pick the suggestion | 0.95 | 0.90–0.97 |
| Click a visible control labelled in the person's own words | 0.95 | 0.90–0.97 |
| Click a control in a side column, a menu or a list of subtypes, or a secondary button | 0.85 | 0.75–0.90 |
| Click a control whose label isn't in the person's words | 0.65 | 0.50–0.75 |
| Reach a target in a block that may sit below the fold | 0.85 | 0.70–0.90 |
| Click a visible mark that opens something (an underlined figure), told about once | 0.85 | extrapolated |
| Press a keyboard shortcut the person knows | 0.9 | 0.85–0.95 |
| Press a keyboard shortcut never shown, with no hint on screen | 0.2 | 0.05–0.40 |
| Hover, right-click, drag, or click an unmarked value, done before | 0.7 | 0.40–0.75 |
| Hover, right-click, drag, or click an unmarked value, never shown | 0.4 | 0.40–0.75, bottom |
| Pick one of many rows the screen doesn't mark (knowledge it doesn't give) | 0.4 or less | none |
| Press a labelled button (Save) | 0.9 | extrapolated |
| Ask the in-app agent in their own words | 0.9 | extrapolated |
| The agent's answer is right | from an eval of several runs, never one | none |
| Read a labelled value | 0.97 | 0.95–0.99 |
| Interpret a trace, a ranked list or a breakdown | 0.85 | 0.70–0.90 |
| Read a chart for a trend | 0.8 | 0.70–0.90 |
| Tally more than five rows by hand | 0.05 or less | none: it's whether anyone would, not skill |

- **A hidden move's odds turn on one fact: has this person been told about it?** Knowing a shortcut is 0.9; one never shown, with no hint, is 0.2. Users don't drift onto hidden features with experience (Lane et al. 2005); a cue on screen or a small cost on the old way moves them (Grossman et al. 2007). Mark the step `hidden:` with its kind (`shortcut`, `hover`, `drag`, `right-click`, `unmarked`) and `told:` with how the person learned it (`"⌘K hint in the search box"`, `"onboarding tour"`, `"used it before"`) or `false`. The render warns when a hidden step leaves `told` out.
- **A proposed feature is told only if the plan tells people.** Score it as known only when the proposal includes the hint or the teaching, and name that in the step's `adds` so it lands on the build list. A shortcut the proposal designed is as untold as one the app shipped years ago.
- **The same control scores the same on every path** unless the screen around it changed. When it did, say what changed in `why`.
- **Steps aren't independent.** About 87% of people finish a task after a right first click, against about 46% after a wrong one (first-click studies on websites). A path's product ignores that recovery; read it as a floor for one try, and compare paths, not absolute figures.

#### Moving to a new feature, optional

Whether people move to a new feature is its own figure, not part of `p`: P(uses it) = P(aware) × P(chooses it over the way they already know). Both start low. Awareness rises with a hint on screen, a launch note or training; choosing rises when the new way is visibly shorter or the old one costs more. Neither has a published number, so measure both from product events after a launch (saw the hint, used the feature) and estimate only until then.

To show it, give a step on a proposed path `uptake: {aware: 0.4, chooses: 0.5, source: estimate}`, with `source` naming the events behind measured figures. The viewer tags the step and, under the path's odds, shows the share who take the path right after launch (the product of its steps' `aware × chooses`) and the share who take it and land. Leave `uptake` out and the path shows `p` alone.

### Wrong turns, gaps, adds

- `wrong_turns`: where a reasonable person goes wrong (`at`), what they do (`turn`), and what it costs them (`cost`). Two or three per scenario, the ones a proposal should fix.
- Scenario `gaps`: short names of what the app can't do that this scenario runs into. Map-level `gaps` collect them with a `detail` and the scenario ids, for the Gaps tab.
- On a proposed path, every step carries `adds`: what has to exist for it to show what it says (a new screen, new content on an existing screen, a new link, a data change), or "Exists today" when it already works. This is what turns a proposed path into a build list.

### Copy

Map titles, subtitles and surface summaries show on the graph: write them as a teammate would (see `byron-ui-taste` "Diagram copy"): no "this diagram shows", no filler. The subtitle is the takeaway in about ten words.

## Screenshots: an optional recipe

The map is useful without a single picture: cards stay text-only and no empty frames are drawn. Add pictures when proof matters (a review, a usability argument), never as a prerequisite.

- **Surface pictures** go in `shots:` (first one shows in the hover card; others with a `label` show in the card). Path picture paths are relative to the YAML, or to `shots_base` when set.
- **Step pictures** go in a step's `shot:`; a path's `end_shot` shows what's on screen after the last step.
- To capture them, drive the real app with Playwright at a laptop size (1440×900). A short script per map does it; for each step:
  - Find the step's target by role, text, or scope (sidebar, main, right column), and ring it: a red outline on the element (or on the box that has to scroll), plus a ring and a short label ("Click", "Scroll ↓", "Type the question, Enter") at the point acted on.
  - Take both a crop around the target with context (about 760×470 minimum) as `src` and the full screen as `full`; the lightbox swaps between them.
  - Measure before acting: is the target in view without scrolling (`below_fold: true` when not), is it inside an inner scroller (`inner_scroller: true`), how many screens tall the page is (`screens: 1.7`), and whether it was found at all (`missing: true`). The viewer turns these into tags on the picture.
  - Then do the step (click, scroll into view, type and Enter), wait for the page to settle (for an agent answer, until the text stops changing), and move on. Keep app-specific capture hints in a step's `capture:` field; renderers ignore it.
- Skip pictures for proposed steps: there's no screen yet.

## What the shell does and doesn't do

Does: draws the graph with draftably (groups, surfaces, transitions; proposed dashed violet; `layout_hints` appended as raw draftably lines when the automatic layout needs help); pan, wheel zoom, fit; hover cards with neighbours in focus; a lit, numbered path per scenario that zooms to fit; hidden and told tags on steps; uptake right after launch when steps carry `uptake`; scenario, surfaces, gaps and "how to read" tabs; step pictures with fold, scroller and page-height tags, and a crop/full lightbox; URL state for scenario, path, tab and surface; live redraw under `--watch`.

Doesn't: a cross-scenario scorecard, freshness checks against `files` (srcly's job), capture automation, editing in the page, or any link to tickets or PRs.

## Example

`examples/plan-viewer.yaml` is a graph-only map (layer 1) of [planboard](https://github.com/byronwall/planboard), a local Markdown planning viewer, written from its code in one pass with no scenarios or pictures. `examples/plan-viewer-graph.png` and `examples/plan-viewer-surface.png` are its render. [references/schema.md](references/schema.md) shows the scenario, path and step fields for layers 2 and 3.
