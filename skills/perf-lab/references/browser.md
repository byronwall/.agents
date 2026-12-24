# Time a click or a page load

`scripts/browser.mjs` drives a real page in headless Chrome and prints `PERF` numbers, so it works as an arm.

```bash
B=~/.agents/skills/perf-lab/scripts/browser.mjs
python3 $P run OUT --metric action_ms \
  --arm before="node $B http://localhost:4101 --ready '.row' --click '#sort' --until 'document.querySelector(\".row\").textContent===\"A\"' --show 'document.querySelector(\"table\").innerText'" \
  --arm after="node $B http://localhost:4102 --ready '.row' --click '#sort' --until 'document.querySelector(\".row\").textContent===\"A\"' --show 'document.querySelector(\"table\").innerText'"
```

1. **Name one action and its end.** For example, from the click on a filter to the first frame that shows the new rows. `--until` is the condition for that end. It must be false before the click.
2. **Serve a production build of each version** on its own port, both at the same time, with the same data. Two ports also keep `localStorage` apart.
3. **Print what the page shows** with `--show`, so that the outputs are compared.
4. **Read the first time and the later ones apart.** `action_ms` is the first. With `--repeat 5 --reset JS`, `again_ms` is the median of the rest.
5. **Compare `action_ms` with `blocked_ms`.** A slow action with no long task is waiting for a request, a lazy module or a timer.
6. **Record it** with `stacks`. The flame graph is then the page's main thread. Minified names need a build with names kept.
7. **Test the cause.** Turn that one piece of work off, and check that the time goes with it.

`--slow 4` slows the CPU 4 times, as a stand-in for a phone. `--size 390x844` sets the page size. All flags are in the head of the script.

A page behind a sign-in does not work here. Record a trace in DevTools, and bring it in with `stacks --profile trace.json`.
