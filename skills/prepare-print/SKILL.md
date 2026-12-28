---
name: prepare-print
description: Design or review printable 3D models, CAD parts and articulated toys. Prepare Bambu Studio 3MF files, check A1 plates and compare filament and time offline.
---

# Prepare a print

Keep this workflow offline. Stop at review. Never connect to a printer, read live AMS status, upload, or start a print through this skill.

Run one job at a time on the shared Mac. Finish each slice, geometry check or render before starting another. Reuse saved results for an unchanged project, slicer version and settings. Check the input hash and record it with the results.

## Choose the 3D modeler and reviewer

Follow the 3D modeling exception in `~/.agents/AGENTS.md` before assigning geometry work. Unless Byron specifies otherwise, only Opus and Astra may model or judge geometry.

| Session | Builder | Preferred independent reviewer |
|---|---|---|
| Claude | Opus 5.6 | GPT-6.3 Astra |
| Codex | GPT-6.3 Astra | Opus 5.6 |

For a new design or substantial revision, request one focused review when available and permitted. Give the other model the brief, dimensions and matching one-color views of the export. Include joint sections and moved poses when relevant. Omit the maker's name and preferred answer. Ask what looks wrong, what could bind or break, and which change would help most. Check that change on the revised export. Keep blind trials independent until the designs are frozen.

## Select the geometry

- Start with the selected original. Save the source link, creator, license, units and editable recipe. Keep preview poses separate from the print mesh.
- When a toy is the reference, match motion as well as size. Keep joint and lock dimensions fixed when changing decorative parts. Compare both versions at the same scale and camera angle.
- Record expected shell counts. Moving links need separate shells. Never union them merely to clear a disconnected-shell warning.
- Inspect the changed joint in section and at the first unsupported layer. For a container check the opening, usable volume and closure separately. Recommend a small physical sample for a new fit.

## Moving creatures

For requested movement, check the creature project's joint library before proposing a new mechanism.
In Print Studio follow the expedition skill and Admin / Inventory → Joints. Record the matching preset and moving shells.
Name the fixed part and moving part. Specify allowed rotations and translations in the parent frame, travel, load and any required return or holding force. A free hinge cannot guarantee a held pose.
Distinguish a fixed pose, an available mechanism and an experimental design. Check the current grammar and an actual example before writing a recipe.
For Print Studio beads, omit `angle`. Join only the top of the spoke to the host. Keep the moving rim clear throughout its sweep. Check the remaining wall and finger access.
Inspect neutral, intermediate and extreme poses on the exported shells. Keep the eyes, pupils, muzzle and mouth together on the intended moving head. A visible feature can belong to the wrong shell.
Check foot contact and balance for each animal after sizing and posing. A layout that works on one body can tip another.
Resize the host in the recipe. Preserve working gaps in millimetres. Slice the regenerated model at 100%.
Check retention in an axial section. Sweep the decorated parts together. Inspect support paths for bridges between moving shells.
Use the actual preset settings. Separate digital clearance from physical release, wear and stability.

## Inspect the saved project

Confirm the intended printer, nozzle, bed, material and process. Distinguish the full-size A1 from the A1 mini. Check object assignments in each plate's local coordinates. A project-wide bounding box can span several beds.

For a generated Bambu project, list changed process keys in the process entry of `different_settings_to_system`. Preserve existing entries. Studio can silently restore preset defaults when this list is empty. On Pocket Pals, the CLI used tree supports but desktop Studio dropped them and flagged a floating region. Reopen the editable project in Studio. Verify the wall count, infill, support type, threshold and actual support paths after slicing. Compare grams and time with the offline slice. Correct missing overrides before handoff. A matching filename or thumbnail alone proves little.

If a fresh slice is needed, use a new output directory and the installed Studio CLI. Run once for the whole project. Lower the scheduling priority on this Mac.

```sh
out=$(mktemp -d)
studio=/Applications/BambuStudio.app/Contents/MacOS/BambuStudio
nice -n 10 "$studio" --datadir "$out/data" --slice 0 --outputdir "$out" --export-3mf review.gcode.3mf "$project"
```

Set project to the absolute path of the saved, configured 3MF first. Stop on a failed slice. For existing outputs, set out to the matching directory. Run this from the skill directory.

```sh
python3 scripts/plate_card.py "$out"
```

The reader expects Studio 2.9 CLI result.json and plate_N.gcode files from one run. Exit 1 means incomplete evidence. Exit 2 means review warnings. Exit 0 only means the reader found no Studio warnings. Compare every object and setting with the request. Review Preview for unsupported regions, first-layer contact and trapped supports. Keep unknowns explicit.

## Reduce print time without losing quality

Prefer the fastest measured plate that preserves detail, strength, size, fit and reliable support removal. Keep the original project. Compare total Studio time including startup and grams including supports. Change one factor per comparison. Record any linked changes.

1. Try a compact layout first. Keep scale, orientation, plate sequence, material and process fixed. Check travel, bed contact, cooling, part clearance and support paths for every object. Allow room for brims and trees. Never apply by-layer spacing to sequential prints.
2. Check that Studio rendered the new layout. When repacking a 3MF, drop stale embedded PNG previews before Studio exports fresh ones. Verify object positions in the slice and compare actual toolpaths. Check nested warnings and Metadata/slice_info.config.
3. Treat fewer walls as a strength trade-off. Treat thicker layers and changed support gaps as detail and underside trade-offs. Test these separately before combining them. Keep size changes separate and preserve functional clearances. Avoid making any of these defaults from slicer estimates alone.
4. When available, compare a physical sample with the original. Inspect faces, small features, layer lines, overhangs, support marks, strength and any moving parts. Record actual elapsed time and defects. Apply a successful result only to comparable models and materials.

Example from seven 80% Pocket Pals on an A1 with a 0.4 mm nozzle, Generic PLA, 10% gyroid and tree supports. All numbers are Studio estimates.

| Layout | Layer mm | Walls | Total time | PLA g |
| --- | ---: | ---: | ---: | ---: |
| Spread | 0.20 | 3 | 2h 34m 25s | 49.89 |
| Compact | 0.20 | 3 | 2h 31m 39s | 49.89 |
| Compact | 0.20 | 2 | 2h 17m 36s | 41.95 |
| Compact | 0.24 | 3 | 2h 21m 54s | 51.06 |
| Compact | 0.24 | 2 | 2h 09m 30s | 43.34 |

Packing saved 2m 46s. Two walls saved a further 14m 03s. The 0.24 mm tests also used 0.24 mm support gaps. They used more PLA than 0.20 mm at each wall count. Re-slice each new design before predicting savings.

## Return one card per plate

Show object names, revision, profile, time and grams, warnings and the next check. Add top, side and detail views when available. For color work compare material per copy, flush, tower and swaps from actual slices. Distinguish project colors from physical slot assignments. Leave unmeasured quantities unknown.

Record prepared, sent, finished and physically verified separately for each object. A successful test piece only verifies the features it contains.

## Prior art

[Panda Panda Panda](https://github.com/mvanhorn/panda-panda-panda) inspired the receipt, plate and material checks. Its slice command can re-slice the entire project for each requested plate. Read Studio's nested plate warnings even when another tool reports success. This skill needs no Panda installation.
