# Taste log

Byron's reactions to art-direction work, newest run first. Each line has the date, the surface, his words where we have them, and the rule we took from it. Read this file before phase 3, and check each line in the review.

When a reaction comes up in two runs, move it into `byron-ui-taste` as a rule, and mark it here as "promoted".

## 2026-12-19/20 · srcly treemap and app color (Mondrian run, TASK-0190)

**What he liked**
- Moss minimal won: "mostly neutral colors and does not have large chunks of black everywhere". He favors the quietest direction for a tool he uses all day.
- He liked the print style's texture at first ("really really like the textures"), then rejected grain once he saw it at full size. Texture appeals as an idea; it must carry data to stay.
- Dot count (pips) won: "the least visually noisy while still showing something useful".
- A pattern that carries a second variable, "orthogonal" to the first (complexity color, churn dots).
- After the app-wide roll-out: "all much better", "pretty close to good".

**What he rejected**
- Grain: "feels like blur or some sort of rendering error". Rule: no texture without a job, and nothing that can look like a render fault.
- Stripes: "too much". Corner block: "too subtle". Inner frame: "too hard to interpret since it relies on differences in line thickness that are not obvious". Rule: counted marks, not compared ones.
- Dot density and dot size: "paint way too much ink and are overwhelming". Rule: least ink that still reads.
- The blue in Classic: "confused by the blue color". Rule: no hue without a meaning a viewer can name.
- The old heat ramp: "way too much color change on screen". Rule: calm by default, color only when a value is worth a look.
- Inside a file: "A wall of empty boxes is not useful." Rule: every zoom level gets color and text that make sense there.
- Two color bands that both read "13". Rule: equal values share a color.

**What he asked for without being asked first**
- "All colored things have a text label. We have too little text."
- "The color legend visible on screen at all times. Since it is somewhat non-traditional, it needs to be self evident with a legend."
- One strip for the key and its picker, near the top: "Right now we have two controls on opposite sides of the screen." Users may pick the value behind the dots, but not the dot form.
- The key stays on one line when space is short; the dots part of the key gives way first (#1084).
- "How to see live? What is URL." Always give the live URL.
