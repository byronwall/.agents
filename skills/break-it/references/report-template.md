# Report template

Write `report.md` in the run folder in this shape. Lead with what broke. Keep held results to the table: they show coverage, not findings.

```markdown
# Break-it: <change, with a few words on what it is> at <short sha>

**Verdict:** <"Not run against the app:" first, when nothing reached a real entry point> <one sentence: what broke at the tested boundary, or which tested behaviors held and where coverage stopped>. <n> candidates: <n> breaks that count (`cheese.py finish`), <n> minor, <n> pre-existing, <n> held, <n> inconclusive, <n> untested; by triage, <n> test, <n> accepted risk (<n> of them probed anyway), <n> skipped.

- **Target:** `<base>...<head>`, run against <dev server / test harness / unit probe>, <date>
- **Boundary:** [1-boundary.draft](diagrams/1-boundary.draft) — <one line: the entry points and where failures show>
- **Ledger:** [ledger.json](ledger.json)

![Where <thing> meets the outside](diagrams/1-boundary.draft)

## Fix list

<paste the fix list from `cheese.py finish ledger.json`: one row per new break worse than cosmetic, what closes it and who owns it. "None" when nothing new broke.>

When a fix has landed, its `F` rows go here too: the original probe and one neighboring shape on the fix commit. A broken `F` row (a fix regression) is the first row.

## Plain journey

The two or three common actions done on head and base, with the side-by-side screenshots or output, and any difference (C0).

## Results

<paste `cheese.py results ledger.json`>

## What broke

### C<n> · <title>

![C<n> <short name>](diagrams/2-c<n>-<name>.draft)

- **Holes that line up:** <condition (band)>, <condition (band)> … — <who hits it>
- **What happens:** <`user_sees`: the harm in the user's words, at its destination>
- **Reached:** <entry | broke-below at stack or unit, and what reaching the entry point would take>
- **New or pre-existing:** <base: same → pre-existing on base, name it as future work | base: differs → this change introduced it>
- **Evidence:** [<file>](<file>) — <the one line that shows it>
- **Fix:** <the smallest change that shuts one slice, and which slice>; <verified: probe now holds, control still fails | not attempted>

## Claims that don't hold

Each claim from the PR description, docs or comments that a probe contradicted, with the probe and its output. Listed whatever the harm, because the reviewer will take the claim at face value.

## Minor

<one line per cosmetic break from `cheese.py finish`'s "Minor (cosmetic)" list, and each broke-below with `route: "none"`. No cards, no diagrams; not in the verdict's count.>

## Pre-existing breaks

One line each for `base: same` breaks, with a link to the drafted issue (`issue` in the ledger). They don't block the change and stay out of the verdict. A `base: same` break that this change makes reachable (`newly_reachable`) is not here: it is on the fix list.

## Accepted risk

One line each for **note** candidates: the holes, who'd hit it, and why it's acceptable now ("requires simultaneous imports of the same file; observed on base"). A note candidate that a cheap probe broke stays here, with its result, unless the probe moved a band (then re-triage it).

## Test gaps

First line, the denominator: `<n> changed functions, <m> swept by srcly (<k> mutants: <a> killed, <b> survived, <c> N/A); <d> defenses the change adds, <e> mutated by hand`.

Second line, from `cheese.py finish`: survivors triaged (real, equivalent, noise), tests proven, properties that kill a mutant.

Then behavior that held but that the suite would not catch if it regressed: each surviving mutant (srcly ID, file:line, old → new) with its triage. Under each real survivor on a defense, the proven test as a suggestion, in full in a code block, with the replay receipt that shows it passes on the original and kills the mutant; or its `no_test` reason. Weak kills, where only an unrelated test failed, go here too.

### Properties

One per law-shaped claim that earned one: the claim quoted with where it is made, the property in full, its seed, and the mutants it kills (ids, file:line, old → new) with the receipt. Add the shrunk counterexample when it is an input the example tests don't build. A property that killed nothing gets one line: "held, proves nothing new", not shipped.

## Coverage gaps

Include each gap from `cheese.py finish ledger.json` with its reason and any lower-level observation. Use `untested` for candidates skipped at triage.
```

## Notes on the shape

- The verdict counts must match the ledger. Generate the table; don't hand-type it.
- "Pre-existing" never blocks the change on its own, but it is still a finding: it goes to the one-level-up pass or future work.
- Links are relative to the report so the folder can move.
