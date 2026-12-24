# From a trial to a migration

Use this only when the user says to ship. A trial's report says what was not checked: that list is where a migration starts. Nobody has shipped Blood with this skill yet, so correct this file as you go.

## Before the first PR

1. **Check that the trial still holds:** the project's current code, not the pinned copy. Run `check` and `time` again.
2. **Check the version:** is there a newer Blood? Build the lane with it apart, run `check`, then choose one pin for the whole migration.
3. **Say the cost again,** with the platforms this project really has, and get a clear yes.

## Order of work

Each step can stand alone. Stack them as PRs.

1. **Move the callers to the new boundary** (bytes in place of objects, one command in place of many calls), with the old code still behind it. This helps any version, and shows in the real app how much of the gain is left.
2. **Ship the improved original** behind that boundary. It becomes the fallback and the source of truth.
3. **Put the referee in the project:** a CI job that compares both on a fixed set of inputs, for each change to either side.
4. **Add the Blood program, off by default.** The wrapper picks it when the binary is there and the input is one it handles. Log every fallback with its reason.
5. **Run it on every platform** the project supports, in the app, the CLI and the full test suite.
6. **Turn it on.** Look at the fallback log after a week of real use.

## What must be there

| Need | Detail |
|---|---|
| Compiler | One exact version in CI. No promise of compatibility before 1.0, so an upgrade is its own PR with a full `check` |
| Binaries | One per platform and architecture, built in CI, in the package. macOS binaries that people download also need signing |
| C code | Pinned to the versions the old code uses, with the origin of each file written down |
| Crash and hang | The program names the item it was on. The wrapper tries again with that item in the old code. Test both with a forced crash and a forced hang |
| Fallback | Every input type the program does not handle. It is a second copy of the rules, and it must stay in step |
| Test hooks | Not in the shipped build |

Drop the fallback only when the Blood side handles every input type, every platform has a binary, and the user agrees to lose the second copy.

If the project does not need to be in Blood, say so once: Rust, Zig or C++ should get close to the same speed with a stable toolchain. Nobody has measured that here.
