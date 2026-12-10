# Diagrams for a break-it pass

Two kinds, and only these two, both Draftably `.draft` files (read the `draftably` skill first). Number them so they sort: `1-boundary.draft`, `2-c1-duplicate-import.draft`, …

## One style for the whole run

A reader looks at several of these in a row. They must tell at a glance which kind each is and whether anything broke, without reading the legend.

- **Title starts with the kind and verdict:** `Boundary · <what it is>`, `Broke · C2 · <title>`, `Broke below the entry point · C4 · …`, `Held · C1 · …`. `cheese.py draft` writes the Swiss-cheese prefix from the ledger status.
- **One palette, one meaning per color, in every diagram of the run:**

| Color | Means, everywhere |
| --- | --- |
| `red` | What the user sees when it breaks. Never on a held or untested candidate |
| `amber` | A hole that is often open |
| `orange` | A hole that is rarely open |
| `mint` | A defense that held, and what the user sees instead |
| `blue` | The code this change touches (boundary only) |
| `slate` | Everything structural: who starts it, each defense layer, actors, outputs |

- **One layout per kind:** Swiss-cheese diagrams read left to right and wrap into rows (`layout root flow gap=32 direction=right`, written by the script; don't `vary` it). Boundaries read left to right in four columns.
- **User language in every box:** the last box is `user_sees`, in the user's words. Hole conditions are situations the user or operator would recognize; code references go in the ledger's `note`.

## 1. The boundary

One diagram per run. It answers "where does this change meet the outside, and where would a break show?"

- **Groups, left to right:** who calls it (actors, including the unexpected ones), what selects the path (config, flags, deploy templates), the change itself, and the outputs at their destinations. Title each group by what is in it ("Stored rows and the editor table"), not by its role: the planning workspace lint rejects generic titles such as "Where it shows".
- **Every box joins its group with `in=<group>`.** Indentation means nothing: a `node` indented under a `group` line with no `in=` sits outside it, the group draws as an empty frame, and `draftably check` still passes. Seven boundary diagrams shipped that way before anyone noticed. Look at the render before handing it over.
- **Edges:** each actor to the entry it reaches; config to the code it selects (`kind=async` for deploy-time selection); the change to each output.
- **Seams:** label the edge where a fault can be injected with `seam: <what>` ("seam: retry repeats the import"). Keep it to the seams that produced candidates.
- **Outcomes on the seams:** for each tested candidate that broke, and the held one whose defense is the point of the change, add one small box beside the output where it showed: `node o3 "C3 · broke\nthe total reads 3, not 40" color=red in=<outputs group>` or `color=mint` for held, with an edge from that output. Untested and cosmetic candidates get no box. The boundary is the diagram Byron reads first and the one attached to PRs, so it carries what was found, not only where you looked.
- **Colors:** from the run palette above: changed code in `blue`, outcome boxes `red` (broke) or `mint` (held), everything else `slate`. Never `amber` or `orange` in a boundary: those mean holes.
- Start with `layout root flow gap=48 fit=slide`, run `draftably check --metrics --fit slide`, and if it reports crossings let `draftably vary <file> --fit slide` pick; a reading-right `compound-flow` usually wins for this shape.

Worked example: [boundary-example.draft](boundary-example.draft).

Two warnings come up often. `[stranded]` on the actors means they sit far from the deep node they all call: merge actors that reach the same entry into one box, add `frame=soft` on the groups (a group attribute, not a layout line), or let `vary --fit slide` re-lay it. `backward-side` on an edge into the change: add `to=left` on that edge.

If it needs more than about a dozen boxes, the inspection walked too far; cut the actors and outputs no candidate uses.

## 2. Swiss cheese, one per candidate that matters

Draw one for each of the (at most three) most serious breaks, and at most one for a `held` candidate whose defense is the point of the change. Cosmetic breaks get none, and other breaks stay as rows in the results table. Generate the skeleton from the ledger:

```bash
python3 ~/.agents/skills/break-it/scripts/cheese.py draft <run>/ledger.json C1 > <run>/diagrams/2-c1-duplicate-import.draft
```

The skeleton reads left to right: who starts it, then one group per slice with the hole that was open (amber when often open, orange when rarely open), then what the user sees in red. A `held` candidate ends at the slice that held (mint), then a mint box with what the user sees instead. Every Swiss-cheese diagram carries the same five-line legend, so they read alike.

Worked example: [cheese-example.draft](cheese-example.draft).

Then, by hand:

- **Write the subtitle** as the finding, about ten words: "A retry can store the same rows twice". The script's fallback subtitle is a placeholder; replace it, or set `subtitle` in the ledger and regenerate.
- **Name each slice** after the defense, not the code: "Retry", "Storage".
- Keep the condition text short (two to six words before the `\n`); the band goes on the second line.

## Copy rules

Byron reads the title and subtitle first, so they carry the finding.

- The title names the thing; the subtitle says what you found. Never describe the drawing ("this diagram shows", "left to right, the holes…").
- No words from the brief ("overview", "at a glance", "takeaway") and no filler (robust, comprehensive, seamless, crucial, potentially).
- Every reference carries its meaning: name the change next to its issue number.
- In Byron's planning workspace, `npm run lint -- <file.draft>` checks the worst of these; passing it is the floor.
