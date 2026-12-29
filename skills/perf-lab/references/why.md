# Why it is slow: `why`

The tool is perfly (github.com/byronwall/perfly). The command is `npx perfly`. The program under test needs no change.

| You have | Command |
|---|---|
| A command | `why -- node build.js`, `why -- python job.py` |
| A server | `why --port 3000 --drive 'node load.mjs' -- node server.js` |
| A click or a page load | `why --url URL --click '#save' --click '#next' -- node server.js` |
| Typing, a key, an upload or a dialog in a page | `why --url URL --do 'type #q => shoes' --do 'press Enter' -- node server.js`. Steps run in the order given. |
| A native program (C, C++, Rust, Swift, Go) | `why --native -- ./program`. A program that Apple signs refuses it. |
| Slow requests among fast ones of the same kind | `slow DIR 'GET /shop'` |
| A Node server that already runs | `attach :3000 --seconds 10 --drive '...'` (no restart) |
| A recording | `explain DIR`, `root DIR N`, `page DIR --open`; `explain DIR --json` for a program |
| Two recordings | `compare BEFORE AFTER`, or `page AFTER --before BEFORE --open` |
| A time that changed a little | `compare B1 B2 B3 -- A1 A2 A3`: 3 or more of each, made in turn |
| One finding to show to a person | `picture DIR F1`, or `picture DIR --before DIR` |

`why` ends with the program's own exit code, and it stops the server when the drive command ends. Use a port of its own: do not stop or record a server that Byron runs.

## Read it

1. Read the table of kinds: which kind is slow, and what it waited for.
2. Read all the findings of the first screen, not only F1. Each has evidence, how it is known, the saving, the limit and the next step. Up to 0.3.0, F1 can be a small part of the time: look for the finding with the largest time.
3. Open one example with `root DIR N`, and check the finding against the code before you change it.

For a person, open `page.html`. It starts on a timeline of all events (for a command: its steps). Drag to zoom, click an event, then click a part of it for the cause, the code and the fix. The URL keeps the state, so you can link to one event: `page.html#r=178`, one fix: `#f=F1`, or a time range in microseconds: `#t=2000000-3200000`.

For memory, open the list Memory (`page.html#m=memory`): the most on the heap, what a full collection leaves, which functions allocate, and which events allocate most. The text output has one Memory line, and `root DIR N` says what that event allocated. RAM includes the recorder; the heap does not. Python gives only RAM.

- **measured**, **inferred** and **bound** are not the same. Say which one you quote. A bound is "at most".
- **unknown** is time that nothing recorded explains. Say it. Do not guess what it was.
- A saving comes from a replay of the recording. It is a prediction: prove the fix with `perf.py run`. In a test with real fixes, the predicted saving was 1 to 25% higher than the measured one for the code that was fixed. Side effects on other requests were not reliable.
- "Do not optimize" is about the time of requests only. Work of a timer can still hold the event loop, and a later request then waits for it.
- perfly 0.3.0 does not count repeated work. When one function has most of the CPU, count its calls and compare their arguments before you make it faster: often the same call is made many times. For Node, `NODE_V8_COVERAGE=DIR node build.js` writes the number of calls of each function. Then log the arguments of the heavy one in a copy of the program.
- "Move off the loop" means that the code still takes its time for its own request, but the others do not wait for it.
- "queue behind other work" means that the step was ready and another request's code held the thread. Fix that other code.
- The end of the output says what the recorder did not see. Read it before you say that something did not happen.

## Traps

- The recorder costs time: about 10 to 25% for normal requests, and 2 to 3 times for code that does little but await. Quote shares and causes, not milliseconds.
- One request at a time shows no queue. Drive the server with the concurrency that real use has.
- A busy Mac changes the result. `compare` gives no verdict when the machine was busier in one of the two.
- Lines of a recording can hold paths and URLs of the program. Do not publish a page from work material.

## Names

The SDK is optional (`sdk/js`, `sdk/python/perfly.py`): `span`, `root` (a job), `note` (facts, so that the slow ones can be compared), `usable`, and names for locks, pools and queues. It does nothing without the recorder. Add it when a finding says "unknown" or "(anonymous)", or to learn what the slow requests share.
