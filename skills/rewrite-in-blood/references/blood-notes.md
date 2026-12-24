# Blood notes

Checked on 0.0.22 (macOS arm64, 2026-12-24). On another version, trust `blood guide` and the compiler over this file, and correct the file.

## Toolchain

- `scripts/toolchain.sh [version] [--install]`. It needs Clang 16+. Prebuilt for macOS 15+ arm64, Linux x86-64-v3 and Linux arm64. Windows is experimental. Intel macOS is a build target only.
- The version is a pin: 0.0.19 to 0.0.22 came out in 33 hours. If the project already has a Blood lane, use its version. Do not upgrade in the middle of a trial.
- `blood guide <topic>` fits the compiler you have: `overview language ownership std effects bytes concurrency perf ffi packages testing traps`. `blood map --sig 'std.Vec.*'` prints signatures (run it inside a Blood package). `blood show --docs NAME` explains one. The Blood repository's `examples/`, `std/` and `skills/blood/` are good to read, but check that the checkout is the tag of your version.

## Commands

```sh
blood build lane.main -o lane                    # a program; release is the default
blood build lane --emit cdylib --emit-header lane.h -o liblane.dylib
blood build lane.main --symbols -o lane-sym      # then macOS: sample <pid> 3
blood profile lane.main --lines -- ARGS          # also --alloc, --threads LIST, --against CMD; needs a run over 50 ms
```

`--opt 3`, `--lto thin` and `--pgo` gave nothing in the first rewrite, where 80% of the time was C code. `--pgo` covers Blood code only, and `package.blood` refuses profile flags for C.

## The starter

`assets/starter/` builds as it is: `core.blood` (the part: bytes in, bytes out), `main.blood` (a program over many files on all cores), `lib.blood` (the same part as a C function), `shim.c`. Without C code, delete `shim.c`, the `C` service and the `ffi` block. `lib.blood` needs `ffi`.

- Results of `par_map_dynamic` keep the order of the inputs. `BLOOD_THREADS` sets the width.
- `std.os.args()[0]` is the first argument, not the program's name.
- `main` can return `u8` as the exit status. A trap exits 101. Keep one status for "not handled, use the old code".

## What the compiler will refuse

| Refusal | Do this |
|---|---|
| `moved_read_param` | A plain parameter is borrowed. Write `move x: T` and pass `move x`, or `.clone()` it |
| `view_escapes` in a `for` | The loop borrows its elements. Use `v.drain_with { move x => ... }`, or `for x in move v { ... }` |
| `service_wiring` | `provide { std.tasks.PoolTasks }` at `main`. Below it, write `needs { std.tasks.Tasks }` |
| `trait_impl ... std.Default` | `@derive(std.Default)` on the struct, for `std.mem.take` |
| `unhandled_failure` | Add `?` and `fails { ... }`, or `try { } catch { }`, or the version that returns an `Option` |
| `dot_call`: no `.contains` on `[u8]` | That method is on `Vec` and `str`. Write the loop, or use `std.bytes.find(buf, from, to, needle)` with a slice |
| `untyped_literal` | `let i: u64 = 0`, or `0u64` |
| `invalid_inout_argument` | A `mut` argument must be a local, a field or `v[i]`, not a call |
| `does not admit C symbol` | Give every C and exported symbol one prefix, and list `"prefix_*"` in `ffi.symbols` |
| `cannot index` a `Bytes` | `let b: [u8] = bytes` first |
| `syntax_error` on `x else {` | `let .Some(v) = o else { return }` |

The errors are precise and carry a hint. Build often, fix the first error, build again.

## What will surprise you

- No imports: a `namespace` line at the top of each file, and full names such as `std.bytes.Bytes`. No `as`: `x.to_u64()`. No block comments.
- `let` can be changed. Calls mark `mut` and `move` arguments.
- Integer `+ - *` traps on overflow, in release too. A generator or hash that wraps needs `wrapping_add` and similar, or `@overflow(wrap)` on the function. Conversions do not trap: a value that does not fit wraps.
- `v[i]` borrows and traps out of range. `v.get(i)` clones. Use `get_view`.
- `Vec.remove(i)` moves the rest one item at a time. In a hot loop use `copy_within` and `truncate`: that took one port from 2.4 s to 0.9 s of CPU. Use `swap_remove` when order does not matter.
- Closures cannot be kept in a local or a field.
- `Map` keeps insertion order until a `remove`.
- A C export cannot return a slice: take `mut out: [u8]`, return the length. After a trap it returns 0, so 0 must never be a valid answer.

## Gaps, and what filled them

- **Positional write, signal handlers, `stat` that follows links:** small functions in the C shim.
- **A command with a time limit** runs in its own process group, so the referee and a group kill miss it.
- **Its own packages may differ from yours.** `tree_sitter` had no TypeScript scanner and no matching error recovery. To get the same answer as an existing C library, build that library's exact version from `c_sources`. PyPI source packages can leave out C files: take them from the same version's tag and compare the files both have.
- **`std.json.put_f64` and `push_str_bytes`** wrote the same bytes as pydantic's serializer. For JavaScript they differ: `put_f64` writes `0.0`, `1.0` and `1e-6`.
- **WebAssembly** (`--target wasm32-unknown-unknown --emit cdylib`) needs `wasm-ld` (`brew install lld`: ask before you install it). This skill has not built it yet. If it is missing and the project runs in a browser, measure a native lane as the upper limit, and say that it is not what would ship.

## What made Blood code fast

One program with threads in place of worker processes. Each thread writes its own part of the output, and the main thread joins the parts. Largest items first. Buffers kept between items. A block allocator per thread under the C library, reset for each item (371 to 342 ms). Then look at the C code: the Blood logic was a few percent.
