# Scope, contract and referee

## The ceiling

`ceiling = total / (total - stage + stays)`

The scan that taught this: 6.6 s in total, 3.9 s of it analysis on 10 workers, and 69% of that work in the TypeScript analyzer. An analyzer that takes no time gives `6.6 / (6.6 - 2.7)`, about 1.7x. The parse inside it was already C, so the real ceiling was lower. A correct port was built, matched on 2,503 files, and gave the scan 1.4x, almost all of which improved Python gave too. Process start, the result tree and the JSON were the rest of the time.

Look for these before you pick a part:

- **Start-up:** interpreter, imports, worker start. A short job can be mostly this.
- **The shape of the result:** one object per item, then a serializer, then a parser in the caller. It was about 30% of a scan.
- **Passing data:** pickling, structured clone, a pipe. For 104 MB, a pipe took 123-139 ms. An unlinked temp file took 29 ms.
- **Work already native:** parsers, regex engines, NumPy, SQLite, zlib. Blood does not make these faster. Measure them alone and put them in `stays`.
- **Work nobody needs:** parsing text that a cheap rule can reject. Fix it in the original first. Both lanes gain.

## Where the code runs decides the boundary

| Project | Boundary | Watch for |
|---|---|---|
| CLI or batch job | A Blood program: arguments in, bytes to a file or stdout | The whole path is possible here, so prefer it |
| Python server | A program for a large job; a shared library through `ctypes` for many small calls | `import ctypes` costs 7-24 ms. A trap in a library returns 0 |
| Node server | A program through `child_process` | Spawn costs several ms per call. A library needs an FFI package |
| Browser | WebAssembly only: one thread, no files | It must beat JIT-compiled JavaScript after the copies in and out. Try typed arrays and a worker first. This skill has not built that route yet, so time an empty WebAssembly call before you choose it |

Time an empty call across the boundary before you port anything.

## The contract

- **One entry:** `run(input) -> bytes`, or one command. Time it from a fresh process.
- **Same output means same bytes.** If you compare parsed values instead, say why, and still compare number formats and key order.
- **Who reads the output:** list the callers. If they turn the bytes back into objects, they keep part of the old cost. In the scan, four callers added 0.7 s to a 0.7 s scan.
- **Failure:** what a bad file, a crash, a hang and an unknown input give today. The new code must do the same or name the difference.
- **Limits:** threads, memory, and the score order (elapsed, CPU, memory unless the user says otherwise).

## Rules hidden in the old language

Read the old code and the library source, and write the rule down before you port. These cost the most time:

- **Python:** `sum()` of floats is compensated since 3.12. `repr(float)` and JSON writers differ at `1e-7` and `1e22`. Sets of strings change order on every run. `str.lower()`, `\w` and `splitlines()` cover Unicode. `pathlib` has its own suffix rule. `round()` rounds halves to even.
- **JavaScript:** every number is an f64, and bit operations are 32-bit signed. `>>>` gives an unsigned value. `Math.round` rounds halves up. `sort()` with no function compares strings, and sorting is stable. String length and index count UTF-16 units. `Map` and object key order is part of the output; integer-like object keys come first. `JSON.stringify` writes `0`, `1` and `0.000001`. `Math.sin`, `Math.pow` and similar are not the same in the last bit in every library.
- **Random numbers:** port the generator, not only the seed. The order and number of calls is part of the contract.

## The referee

`scripts/judge.py` runs each lane as a fresh process. What it guards against, each seen in a real run:

1. **The original does not match itself.** One set in hash order did this. It showed only on the full inputs, because the small one had no such data. Run `self` on every input.
2. **A fallback that hides a crash.** The new program stopped on a bounds check, the wrapper ran the old code, and every byte was right. Make the lane write to `$JUDGE_FALLBACK_LOG` for each fallback.
3. **CPU that misses processes.** A fork server's workers are not children of the timed process: 0.9 s was shown for 5.8 s of real CPU.
4. **A quiet pass on nothing.** An empty answer equals an empty answer.

Use `canon` only for an order that the original does not keep. Do not use it to hide a difference.

**Hard inputs:** real library files from `node_modules` or the standard library, files broken on purpose (cut, with characters removed, with lines swapped), empty, huge, not UTF-8, CRLF, and one of each odd type. For a generator or solver, use a few thousand seeds and the extreme options.

**Short runs:** below about 50 ms, process start and noise are most of the time. Repeat the work inside one run, the same number of times in each lane (a repeat count as an argument), and also report one single call.

**An input that hangs or breaks the original** has no right answer to compare with. Take it out of the corpus, list it in the contract as "not handled", and report it as a bug in the original.

**TypeScript lanes:** if the imports have no file extension, Node cannot run them as they are. Bundle each lane to one `.mjs` file with the project's own esbuild or Vite, with the same settings.
