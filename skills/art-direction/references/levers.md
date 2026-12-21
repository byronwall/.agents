# Levers

A style is a set of independent levers. Set each one on its own, and give each device a job. Change one lever per sweep (SKILL.md phase 6).

For each lever: what to measure in the reference works, how it shows up in a product, the jobs it can carry, and the failure we have seen.

## Ground

- **Measure:** `palette` on the kept works. The largest light neutral is the ground. Mondrian's grounds are warm off-whites and light grays, not `#FFFFFF`.
- **Translate:** the main surface color, plus at most one alternate neutral (srcly: calm `#F7F5EF`, N/A `#ECE9E1`).
- **Jobs:** "nothing to see here". The ground is the calm state of the data.
- **Failure:** two grounds that differ by less than ΔE 10 with no second cue. srcly's calm and N/A are ΔE 4.3 apart, so N/A also needs its hatch.

## Color budget

- **Measure:** `measure` gives the chroma % and tint % per work, and the hues used. Mondrian's grid works: 1.4–7.1% color.
- **Translate:** a maximum color area for a normal screen, set per role. Ration color by share of area, not by item count: the hot items are often the big ones. srcly: red is the worst 3% of the weight, yellow the next 5%.
- **Jobs:** "look here". The budget is what makes color mean something.
- **Failure:** a heat ramp tints most of the surface (srcly before: 13.6% color and 6.9% tint, with orange). "Way too much color change on screen."

## Palette

- **Measure:** `palette` per work. Take the measured hexes, then adjust only for screen contrast.
- **Translate:** the signal colors, one per meaning. Fewer than the works use is fine: srcly took red and yellow and dropped blue.
- **Jobs:** one meaning per hue, the same on every surface.
- **Failure:** a hue with no meaning a viewer can name. Classic's blue tiles (CCN 0) confused Byron. Blue then marked only the selection.

## Color roles

- **Measure:** look at what each hue does in the works: an accent, a field, a counterweight.
- **Translate:** a table of hue, meaning and cutoff, shown in the key. Equal values share a color. A strictly worse value is never calmer.
- **Jobs:** severity, category, selection, brand. Never give one hue two jobs (red for brand and red for "danger").
- **Failure:** cutoffs that fall inside a value, so two bands both read "13".

## Line system

- **Measure:** look at weights and junctions. `edge_density` rises with lines and text, so compare it before against after, not app against painting.
- **Translate:** at most three weights, each tied to a level of structure (srcly: the gap grows with folder depth, so top-level folders get the thickest lines). Square ends, flush junctions, no doubled borders.
- **Jobs:** hierarchy. A thicker line means a bigger boundary.
- **Failure:** 1px gray hairlines everywhere, so the structure does not show. Or black slabs: Byron preferred Moss because it "does not have large chunks of black everywhere".

## Subdivision and composition

- **Measure:** by eye. Unequal splits, a few big areas and many small ones, lines that end at other lines.
- **Translate:** in a data app, the layout comes from the data (a treemap's binary split already looks like Mondrian). On a page, use unequal regions (for example 60/18/12/7/3).
- **Jobs:** importance. Size follows weight.
- **Failure:** equal cells, or a layout changed for looks that breaks the data's own order.

## Negative space

- **Measure:** `light_neutral` %, and the largest calm regions.
- **Translate:** let calm items stay plain. Hide inner detail that adds no fact: srcly hid functions inside files at the folder level, so each file became one flat area.
- **Jobs:** rest, and contrast for the few marked items.
- **Failure:** filling every pixel with a tint, a band or a label background, so it "looks like UI chrome and noise".

## Texture and material

- **Measure:** by eye. Canvas weave, paint ridges, paper grain.
- **Translate:** none by default. Add one only with a job and a key.
- **Jobs:** a second fact, at most.
- **Failure:** grain as decoration "feels like blur or some sort of rendering error". Selective grain (on color only, or for churn) did not save it.

## Pattern (a second channel)

- **Measure:** not in Mondrian. Look at Taeuber-Arp, Anni Albers, Ben-Day dots, Isotype.
- **Translate:** a mark that carries a fact unrelated to the color. Use three levels at most, and counted marks.
- **Jobs:** the second variable (srcly: churn, commits, findings, TODOs, test files).
- **Failure:** stripes are too strong. A corner block is too quiet. An inner frame depends on line thickness that people do not see, and looks like the selection. Dot size and dot density use too much ink. Pips (1–3 squares in a corner) won.

## Type

- **Measure:** look at the movement's graphic design (De Stijl magazine, Swiss posters), not the paintings.
- **Translate:** on an app, keep the app's fonts and change only the size, weight and placement of labels. On a page, type may change.
- **Jobs:** names and values on the marks.
- **Failure:** too little text. "All colored things have a text label." A tile big enough for color is big enough for a name.

## Key (legend)

- **Measure:** not in a painting. This is the lever that makes a painting into a chart.
- **Translate:** always on screen, near the top, in one strip with the controls that change it. It shows real ranges ("CCN ≥ 79") and counts. It says when the meaning changes with zoom ("per function").
- **Jobs:** teaches every other lever's job.
- **Failure:** a key that appears only on hover, sits at the bottom away from its picker, or shows a gradient for a style that has none.

## Motion

- **Measure:** not in a painting. Broadway Boogie Woogie suggests motion along lines.
- **Translate:** activity moves along existing structure. Use 80–450 ms with no bounce, and respect reduced motion.
- **Jobs:** live activity, progress, change.
- **Failure:** motion as decoration. It pulls the eye with nothing to find.

## Depth

- **Measure:** flat works stay flat. Rietveld and Diller suggest planes.
- **Translate:** flat by default. Use a hard offset shadow for a floating plane. No blur, no glass, no gradients unless the contract says so.
- **Jobs:** "this floats above the work" (a popover, an inspector).
- **Failure:** soft shadows and glass break the style at once.
