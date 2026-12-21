# Live build: checks and gotchas

Phase 5 and phase 7 checks that a run on srcly Journeys (TASK-0195, Dec 2026) needed and the skill did not spell out.

## 1. The default view must not change

A trial style lives behind a flag (`?art=transit`). Until a direction wins, the view without the flag must be pixel-identical to `origin/main`.

1. Make a second scratch checkout at the base: `git worktree add --detach <path>/base origin/main`. Link `node_modules` from the style checkout (`ln -s <style>/client/node_modules <base>/client/node_modules`) and start Vite directly (`./node_modules/.bin/vite --port <free> --strictPort`, with the same API port in the env). `pnpm exec` fails its dependency check on a symlink.
2. **Set `server.fs.strict = false` in the base's `vite.config.ts`** (a scratch edit, never committed). Without it, fonts behind the symlink answer 403, the base falls back to another font, and every view shows a false diff (text widths differ by a pixel). A full-page diff with the same bounding box on every view is this fault.
3. Shoot the same views at the same size on both servers, then: `uv run <skill>/scripts/pixeldiff.py shots/base shots/default --strip-prefix today- default-`.
4. A real diff has a small bounding box. srcly: a trial "Style: Default | Transit" switch in the Graph legend changed three views. A trial control shows only when the flag is already in the URL; the user gets the flag from the URL you hand over.

## 2. Screenshots

- Use Playwright from the product's own `node_modules` (`createRequire(<repo>/client/package.json)("@playwright/test")`), one script that loops over views, 1600x1000, `deviceScaleFactor: 1`. Launch Chromium with `--use-mock-keychain --password-store=basic`.
- **Remove toasts before the shot** (a "Loaded saved analysis" toast sat on the Graph key and looked like a clipped legend). Match by text and remove the element.
- A state the page reaches by hover needs a shot of its own: hover a node, hover a move (a gray one and a lit one), hover a rail step. Take element positions from `getPointAtLength` plus `getScreenCTM` for SVG paths, because the bounding box of a group can be empty.
- A script that waits on a selector that never appears runs to the 120s tool limit. Run the whole set in the background and write to a log.

## 3. Label contrast, measured

`review.md` asks for 4.5:1. Probe it from the page: walk the text nodes, take the computed `color` (HTML) or `fill` (SVG), multiply the opacity up the ancestor chain, flatten onto white, and list every text under 4.5. White text on a colored badge shows as 1.0: skip those (the probe does not see the fill). Fix the token, then probe again. A dimmed state the default style also has (srcly: the lane that is not current, at 62% opacity) is reported as shared, not fixed in the trial.

## 4. A budget for a diagram

A diagram contract has no area budget (nothing to ration by area). Set `budget` from the contract's counts instead: `--max-hues` = the hues the contract names (Transit: blue, magenta, red = 3), `--max-chroma` and `--max-tint` a few points above the measured result. A trial that goes over the number it sets for itself is a defect.
