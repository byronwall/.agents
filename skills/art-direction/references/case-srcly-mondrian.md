# Case: srcly, "make the treemap feel like a Mondrian"

Dec 19–20, 2026. Thread "Calm color stack" in the planning workspace; task TASK-0190. Repository: srcly (SolidJS client, canvas treemap laid out by d3 `treemapBinary`).

## The ask

"I want the main surface to feel like art. Please figure out what is missing and give me 3–4 variations to try to dial it in." The input was a ChatGPT thread that listed ten artists (Mondrian, van Doesburg, Moss, Rietveld, Huszár, van der Leck, Diller, Glarner, Taeuber-Arp, Albers) and broke the style into parts: asymmetric balance, recursive splits, lines as elements, a scarce palette (~78% white, 3% blue, 2% red, 1% yellow), negative space, type, and flatness.

## What was wrong (measured afterwards with `art_metrics.py`)

| | Color | Tint | Hues | Ink |
| --- | ---: | ---: | --- | ---: |
| Mondrian, Composition (No. 1) Gray-Red, 1935 | 1.4% | — | red | 7.0% |
| Mondrian, Lozenge Composition, 1921 | 7.1% | — | yellow, blue | 5.4% |
| srcly before (heat ramp) | 13.6% | 6.9% | red, orange, yellow | 0.0% |
| Moss minimal (round 2 pick) | 5.1% | 0.1% | red, yellow | 0.8% |
| Shipped calm color | 3.9% | 0.5% | red, yellow | 0.7% |

The layout already split space like Mondrian. The paint did not: a pastel ramp on most tiles, orange (in no reference work), 1px gray hairlines that hid the folder structure, 20px label bands, and functions drawn inside every file.

## The rounds

1. **Four live styles** behind `?art=`: De Stijl Classic (black lines, red, yellow, blue), Marlow Moss minimal (warm white, thin lines, ~8% color), Broadway Boogie Woogie (yellow streets, small blocks), Printed modernism (charcoal, muted, grain). Color rationed by share of area, not file count. Lines from the d3 padding over a dark ground, thicker by folder depth.
2. **Texture as a channel**: grain only on colored tiles, or grain for churn. Byron: grain "feels like blur or some sort of rendering error". Removed.
3. **Pattern kinds for a second variable** (churn, commits, findings, TODOs, test files): corner block, stripes, dots, inner frame. Only dots were legible. Every colored tile got a name; the key moved on screen for good.
4. **Dot forms**: size, density, count. Count (pips) won for least ink.
5. **Every zoom**: inside a file the map was "a wall of empty boxes". Fix: rank functions inside a file, with a minimum value, and show names and values (picked with `consider-contrast`).
6. **Equal values**: two bands read "13". Fix: tie groups share one rank.
7. **App-wide**: `software-design-sleuth` gave the "calm color" plan. One signal model (`buildCutoffs`, `nodeSignal`) feeds the treemap, sidebar, Hot Spots, Graph, tooltips, Changes, Compare and category views. A `?signalcheck` dev check compared 71,429 scopes with 0 mismatches. Break-it and Codex review found four real breaks, all fixed.
8. **Key and controls**: one strip at the top. The Pattern picker was removed; "Shows" (the value behind the dots) stayed.

Result: seven stacked PRs, [srcly#1065](https://github.com/byronwall/srcly/pull/1065) to [srcly#1071](https://github.com/byronwall/srcly/pull/1071), merged Dec 20. The rule now lives in srcly's `DESIGN.md` under "Metric color: calm by default". Byron's read on the recording afterwards: "all much better", "pretty close to good".

## What the process missed, and this skill now does

- **Nobody looked at a real painting.** ChatGPT showed image carousels; Claude worked from text. Now: phase 2 fetches and measures real works.
- **The palette was a guess** (ChatGPT's suggested hexes). Now: measured hexes and area shares set the contract.
- **Every round was built in code.** Four full styles were built before Byron saw any. Now: Codex comps first, and only the picked directions go live.
- **Byron found the hard cases himself**: the file view, equal values, the key's place. Now: phase 7 lists them before he looks.
- **No review of the look itself**: break-it checked the logic, not whether it read as art. Now: measured checks, a fresh-eyes critic and the taste log.
- **Calm vs N/A** colors are ΔE 4.3 apart; only the hatch separates them. `cvd` now reports such pairs.

## Files

- Screenshots: `~/Projects/srcly/tmp/mondrian/` (rounds 1–6) and `~/Projects/srcly/tmp/calm-color/` (roll-out).
- Plan: srcly `docs/intent/calm-color/` (retired when the stack landed).
- Style code at the end of round 6: `client/src/viz/treemap/utils/artStyles.ts`, `artModel.ts`, and `paintArt` in `TreemapCanvas.tsx`. The shipped model: `client/src/viz/signal/cutoffs.ts`.
