---
name: prepare-print
description: Prepare or review a Bambu Studio 3MF, check a Bambu A1 plate, remix an articulated toy, or compare filament and time before printing. Use for offline checks and reprints.
---

# Prepare a print

Keep this workflow offline. Stop at review. Never connect to a printer, read live AMS status, upload, or start a print through this skill.

Run one job at a time on the shared Mac. Finish each slice, geometry check or render before starting another. Reuse saved results for an unchanged project, slicer version and settings. Check the input hash and record it with the results.

## Select the geometry

- Start with the selected original. Save the source link, creator, license, units and editable recipe. Keep preview poses separate from the print mesh.
- When a toy is the reference, match motion as well as size. Keep joint and lock dimensions fixed when changing decorative parts. Compare both versions at the same scale and camera angle.
- Record expected shell counts. Moving links need separate shells. Never union them merely to clear a disconnected-shell warning.
- Inspect the changed joint in section and at the first unsupported layer. For a container check the opening, usable volume and closure separately. Recommend a small physical sample for a new fit.

## Inspect the saved project

Confirm the intended printer, nozzle, bed, material and process. Distinguish the full-size A1 from the A1 mini. Check object assignments in each plate's local coordinates. A project-wide bounding box can span several beds.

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

## Return one card per plate

Show object names, revision, profile, time and grams, warnings and the next check. Add top, side and detail views when available. For color work compare material per copy, flush, tower and swaps from actual slices. Distinguish project colors from physical slot assignments. Leave unmeasured quantities unknown.

Record prepared, sent, finished and physically verified separately for each object. A successful test piece only verifies the features it contains.

## Prior art

[Panda Panda Panda](https://github.com/mvanhorn/panda-panda-panda) inspired the receipt, plate and material checks. Its slice command can re-slice the entire project for each requested plate. Read Studio's nested plate warnings even when another tool reports success. This skill needs no Panda installation.
