# User flow map schema v0

The canonical source is one YAML file per map. Schema v0 is shared by two renderers: this skill's shell (`shell/render.mjs`) and [srcly](https://github.com/byronwall/srcly). Fields marked **(addition)** are optional fields the shell added to the first v0 draft; a renderer that doesn't know them can ignore them. Nothing in v0 is required except what's marked required below.

## Top level

| Field | Type | Notes |
| --- | --- | --- |
| `map` | string | Short id. Defaults to the file name. |
| `title` | string | Shown in the header and on the graph. |
| `subtitle` | string | **(addition)** The takeaway in about ten words, under the graph title and atop the surfaces list. |
| `modalities` | list of strings | Path kinds this app has (`click`, `agent`, anything else). `proposed` is always available and needn't be listed. Default `[click]`. |
| `groups` | map id → title | Regions of the app. A value may also be `{title: …}`. |
| `surfaces` | map id → surface | Required for anything to draw. |
| `transitions` | list | Moves between surfaces. |
| `scenarios` | list | Layer 2 and 3. Optional. |
| `verbs` | map name → string or `{does, kind}` | **(addition)** Extends or rewords the default verb list. `kind` is `act`, `ask`, `read` or `think` (chip color); a string value keeps the default kind, or `act` for a new verb. |
| `gaps` | list of `{title, detail, scenarios: [id…]}` | **(addition)** Map-wide gaps for the Gaps tab, each pointing at the scenarios that hit it. A bare string is a title. |
| `context` | string | **(addition)** Prose for the "How to read" tab: what the data is, where the map came from, what the pictures show. Blank lines split paragraphs. |
| `sources` | list of `{label, href, note}` or strings | **(addition)** Links shown under "How to read". |
| `shots_base` | path | **(addition)** Where picture paths start, relative to the YAML file (or absolute). Default: the YAML file's folder. |
| `layout_hints` | list of strings | **(addition, shell only)** Raw draftably lines (`stay`, `near`, `order`, `layout`) appended to the generated `.draft`. Surface ids as written; group ids as `g_<id>`. |

Ids for surfaces and groups match `[A-Za-z_][A-Za-z0-9_-]*` and don't collide with each other.

## Surface

```yaml
surfaces:
  invoice:
    title: Invoice page             # required in practice; defaults to the id
    group: billing
    status: proposed                # today (default) or proposed
    summary: lines, payments, reminders   # (addition) the muted line under the name on the graph
    controls: [line items, payment history, Send reminder, "[ previous, ] next"]
    note: A disputed invoice shows no due date and no reason.   # (addition) the surprise
    files: [src/pages/Invoice.tsx]         # optional; durable mode
    capability: invoice-page               # optional; srcly
    shots:                                 # optional
      - shots/invoice.webp                 # a string, or:
      - {src: shots/invoice-mobile.webp, full: shots/invoice-mobile-full.webp, label: On a phone}   # (addition) object form
```

## Transition

```yaml
transitions:
  - {from: invoice_list, to: invoice, label: click a row}
  - {from: search_box, to: p_find, label: Cmd-K, status: proposed}
  - {id: open-row, from: assistant, to: invoice, label: open a row, note: "Rows in an answer can't be opened today"}   # id, note: (addition)
```

`status` defaults to `proposed` when either end is a proposed surface, else `today`. `id` defaults to `<from>--<to>`, with `-2`, `-3` for repeats; ids appear in the SVG's `data-id`.

## Scenario

```yaml
scenarios:
  - id: overdue                         # required, unique
    title: Why are these invoices late?
    who: The finance lead closing the month
    question: Which invoices are late, and is each one a dispute or a missed reminder?
    story: They inherited the accounts last week…
    expect:                             # expected (golden) values, prose, never assertions
      - {value: "3 invoices overdue, 1 disputed", where: Invoices sorted by due date, means: The disputed one is on hold by design}
      - Reminders went out for the other two      # (addition) a bare string is a value
    paths: […]
    wrong_turns:
      - {at: search_box, turn: "Types 'overdue' to find them", cost: Search matches customer names only}
    gaps: [Find anything by name or ID, Filter a list by status]   # (addition) short names
```

## Path and step

```yaml
paths:
  - name: Click through today
    kind: click                         # a declared modality, or proposed
    end_shot: {src: steps/overdue-click-end.webp, screens: 2}   # (addition) the screen after the last step
    steps:
      - at: invoice_list                # required: the surface the step ends on
        via: [sidebar]                  # (addition) surfaces passed through inside this step
        verbs: [Scroll, Scan]
        do: down inside the 40-row table to its last rows
        see: "Rows 23 to 40: three show a red due date"   # (addition) what's on screen after
        p: 0.5                          # estimated chance a first-timer gets it right; optional
        why: The table shows 17 of 40 rows and nothing marks it as scrollable.
        adds: "New screen: Find anything (Cmd-K)"  # proposed paths: what has to exist, or "Exists today"
        hidden: shortcut                # (addition) the screen gives no sign of this move: shortcut, hover, drag, right-click, unmarked
        told: "⌘K hint in the search box"   # (addition) how the person learned the hidden move, or false; p depends on it
        uptake: {aware: 0.4, chooses: 0.5, source: estimate}   # (addition) proposed features: moving to it right after launch
        shot:                           # (addition)
          src: steps/overdue-click-5.webp   # crop around the target
          full: steps/overdue-click-5-full.webp
          below_fold: true              # target started out of view
          inner_scroller: true          # target sits in a box that scrolls on its own
          screens: 1.7                  # page height in screens (tagged at 1.3 and up)
          missing: true                 # capture couldn't find the target
        capture: {…}                    # (addition) app-specific capture hints; renderers ignore it
```

`p` is the chance a read-in person (uses the app regularly, told about each feature once) picks right, from the table in SKILL.md ("Odds are estimates"), the same on today's and proposed paths; [odds.md](odds.md) has its sources. `hidden`, `told` and `uptake` are optional, and a map without them renders as before. A `hidden` step should say `told`: a string naming how the person learned the move, `true`, or `false` (the render warns when it's missing). `uptake` is P(aware) × P(chooses it over the known way) for a new feature; `source` is `estimate` or the product events it was measured from.

The graph lights a path's moves by walking each step's `via` then `at` and matching consecutive pairs to transitions. A path's odds are the product of its steps' `p`, and unknown if any step lacks one. When any step of a path has `uptake`, the viewer also shows the share who take the path right after launch, the product of those steps' `aware × chooses`, and that share times the path's odds. "Trying each path in turn" is `1 − Π(1 − odds)` over the paths that exist today; the proposed figure adds the proposed paths.

## Default verbs

| Verb | Kind | Means |
| --- | --- | --- |
| Click | act | Press a box, row, link, tab or button on screen. |
| Type | act | Type a name, value or ID into a field to find or fill something. Not a request to an agent. |
| Ask | ask | Write a question or request to an in-app agent and send it. |
| Drag | act | Drag across the screen: a lasso, a reorder, a resize. |
| Hover | act | Rest the pointer on something to see a preview without opening it. |
| Scroll | act | Move a page, or a box inside it, to bring hidden content into view. |
| Read | read | Look at a value or sentence the screen already shows. |
| Scan | read | Look down a list for something the screen doesn't mark or sort for you. |
| Recall | think | Remember a value from an earlier screen to use on this one. |
| Work out | think | Do arithmetic or put facts together by hand, outside the app. |
| Decide | think | Make sense of what's on screen and choose what it means or where to go next. |

## Sidecar

Freshness stamps for durable maps live in a generated `<map>.lock.json` (file → content hash). The shell neither reads nor writes it.
