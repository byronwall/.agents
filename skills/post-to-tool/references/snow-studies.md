# Case: Snow Studies (2026-12-30 and 31)

Live at https://byroni.us/snow. The story with pictures: https://byroni.us/blog/snow-studies. The code is in `tools/snow-studies` of the portfolio repository. The full retro is `~/Projects/planning/tasks/TASK-0323/retro.md`.

One post of old photos became a tool that grows real crystals, an article and a video, in about 24 hours. Byron sent about 50 requests on the tool.

| He asked for | What would have given it at the start |
| --- | --- |
| A click that makes sense (four rounds) | [first-touch.md](first-touch.md), before any other view |
| To see what "fern" is, all values in a grid, clear small pictures | Every choice is a picture of its result, clear at 60 px, drawn by the real renderer |
| A snowfall, vary from here, draw one, the science, pan and zoom | The table of views in the skill, on the concept sheet |
| The 48 in the main view, not in a dialog with mixed styles | One renderer, one look, one surface |
| Controls in a narrow left column, all choices on one side, the crystal in the middle | The layout rule |
| Model mode removed, one item for history and science, a slider that became a switch | Two levels at most, and one item for each idea |
| No notes on the crystal | Explanation has its own page |
| Warmer and cooler in place of temperatures, time to the right with an arrow | Plain words on the axis, numbers in small text |
| A drawing that shows filled ice, not a line | The input is drawn in the subject's material |
| "Perfect" ice, 8 messages and 4 builds | Four stills to choose from, before a build |
| The same shape at both ends of a look control | A look control never changes the structure. Prove it with a pixel count |
| Speed, three times | A budget at 2560 × 1300, density 2, from the first version |
| The picture in the panel and the crystal it opens to match | A test that opens each tile and compares |
| The phone | The phone gate, before he looks |

## Notes for a tool that runs on the GPU

- `gl.readPixels` in the frame loop waits for all earlier GPU work. Its removal took the snowfall from about 18 to 55–60 frames a second on a large window.
- Give picture work a budget for each frame, and draw at fewer pixels while something moves.
- perfly starts a headless shell with no GPU. Point its `CHROME` setting at real Chrome with Metal.
- Run one GPU job at a time. Tests, subagents and captures that share the card make false slow numbers and timeouts.
- Show something of the subject within 100 ms of a press, such as a turning crystal in each waiting tile. A blank gray box reads as broken.
- After a speed change, prove that the output is the same on the whole set.
