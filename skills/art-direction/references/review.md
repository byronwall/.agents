# Review

Three parts: measured checks, a fresh-eyes critic, and a taste check. All three must pass. Report each part in `review.md` in the art folder.

## 1. Measured checks

Run them on final screenshots of every view the style reaches, at one fixed size.

```bash
S=<skill>/scripts
uv run $S/art_metrics.py compare --ref refs/<kept works> --target shots/final-*.png
uv run $S/art_metrics.py budget shots/final-*.png --max-chroma <contract, e.g. 6 for 6%> --max-hues <contract> --max-tint <contract, e.g. 5>
uv run $S/art_metrics.py cvd shots/final-main.png --colors "<signal hexes>,<ground hex>" --out shots/cvd
uv run $S/art_metrics.py squint refs/<one kept work> shots/final-main.png --out shots/squint
```

| Check | Pass |
| --- | --- |
| `budget` | Exit 0 on every view |
| `compare` | Each flag has a written reason. More mid neutral and edge density than a painting is normal for an app (text and chrome). A hue that is not in the refs is a defect unless the contract names it. |
| `cvd` | Every signal color is at least ΔE 20 from the others and from the ground, under normal, protan and deutan vision. A weaker pair needs a second cue (a hatch, a label). |
| Squint | At 240px and blurred, the eye lands first on the marks that matter, and the screen looks kin to the reference. |
| Labels | Count the colored or marked items with no label. Every one is too small for text, and the count is in the report. |
| Contrast | Label text on each colored fill is at least 4.5:1. Probe it in the page ([live.md](live.md) section 3): tokens lie when opacity or a parent fill is involved. |
| Agreement | When the style spans surfaces, the dev check (such as srcly's `?signalcheck`) reads 0 mismatches at every scope you tried. |

## 2. Fresh-eyes critic

Start one subagent with the Agent tool, `model: "opus"`: this is judgment work. Give it files, not your conclusions. It must not read code or the build history.

Brief:

```text
You review a visual style as an art director and as the person who uses the tool all
day. You have not seen how it was built.

Files:
- refs/sheet.png and refs/<kept works>: the reference artworks.
- contracts.md: the brief and the chosen direction's lever table (what each device means).
- shots/0-current-*.png: before. shots/final-*.png: after, one per view.

For each device on the final screens (each color, line weight, pattern, label style,
the key), say whether it reads as art, as noise, or as a bug, and why in one line.
Then score each criterion below from 0 to 10, with one line of reason, and give a
ranked fix list of at most 8 items. Name the view and the region for each fix.
Do not suggest new features. Do not praise.
```

| Criterion | 0 | 10 |
| --- | --- | --- |
| Kinship | At thumbnail size, nobody would link it to the references | Clearly from the same family, with no copied composition |
| Every device has a job | Several devices mean nothing a viewer can name | Each device's job is clear from the key or the layout |
| Restraint | Color and ink everywhere | Color only where a value is worth a look |
| Legibility | Colored marks with no names; the key is hidden or unclear | Every mark named; the key explains itself |
| Consistency | Color means different things in different views | Same meaning in every view, zoom and state |
| Nothing reads as a bug | Some texture, blur or gap looks like a render fault | Nothing looks broken |

Pass: no criterion below 7, and no device marked "bug". Fix the material items, at most two rounds, then run the critic once more on the fixed screens only.

## 3. Taste check

- Check each `byron-ui-taste` hard rule on the changed screens. Rule 1 (nothing moves when I interact) is the common miss: a key whose ranges change width when the metric changes moves the toolbar.
- Check each line in [taste-log.md](taste-log.md). Each line is a reaction Byron has already had.

## Report

```markdown
## Review — <direction>, <date>

| Part | Result |
| --- | --- |
| Budget | ok on 6 views (color 3.9%, 2 hues) |
| Compare | edge density high: text and labels (expected) |
| CVD | red/yellow/ground ≥ 39.5 ΔE; calm/N-A 4.3, hatch carries it |
| Labels | 4 unlabeled colored marks, all under 11 px |
| Critic | kinship 8, jobs 9, restraint 9, legibility 7, consistency 8, bugs 9 |
| Taste | rule 1: key width fixed with tabular-nums |

Fixed: …
Open: …
```
