---
name: take-home
description: Guide Byron through a hiring take-home exercise or interview coding assignment. Use for intake from recruiter email, a file, link or starter repo, and to resume design, implementation, verification, submission docs or interview prep for that exercise.
---

# Interview take-home

Make it easy for Byron to understand the assignment, choose a direction, and defend the result. Make it easy for a reviewer to run it and check each claim.

## Start or resume

- With only a company or brief, work through the plan and stop before implementation. Honor narrower requests such as “just mockups.” With end-to-end authorization, keep going through local verification and docs. Ask only about consequential choices the sources leave open.
- Reuse the planning task. On resume, read its latest update, the source brief, decisions and current diff. Check what changed before repeating work. Keep private material and evidence in the task, with working copies outside it. Follow the workspace rules.
- Record the first request timestamp and time zone now. Maintain one short chronological log of Byron's decisions, messages worth quoting, tools used, failed ideas, fixes and evidence. End each session with the current phase, revision, remaining budget, open questions and next concrete action. Link the files.
- Use the named skills below where available and appropriate. For a hard cap, subtract time already spent, including planning if counted. Set a cutoff for extras and stop at the limit. Reserve time for a clean run and disclosure. For a short exercise, keep the plan and checks on one page. A single inline flow can explain the key risk, for example `read → validate all → aggregate → print` with `invalid → exit 2 before printing`.

## Read the actual assignment

1. Open the supplied source. If missing, search Gmail by company, role and assignment terms. Follow the relevant thread, attachments, linked instructions, starter README, tests and submission fields. Avoid starting a timed attempt. If versions conflict, surface the exact conflict.
2. Give Byron the direct reading link first. Identify the deliverable, deadline with zone, hard limits versus estimates, evaluation criteria, required tools, AI and collaboration rules, confidentiality, repository visibility and submission format. Flag unknowns. Respect restrictions before doing any assistance they govern. If AI help is forbidden, stop work on the exercise. Keep private content out of external tools and searches.
3. Build one table from the original wording. Split compound bullets, endpoints, states and delivery instructions into checkable rows. Use stable IDs throughout.

| ID and source section | Required behavior or constraint | Required, optional or added | Decision and deviation | Check and expected result | Actual evidence or gap |
| --- | --- | --- | --- | --- | --- |
| R1 · API | Delete a record by ID | Required | API only. UI deletion unspecified | Delete a synthetic record. Next read returns missing. | Pending |

Replace the example. Distinguish explicit rules from inferences. Track every optional item, including skipped ones. Rank extras by rubric value, demo value, cost and risk. Recommend a cut. A request for polish alone does not select every extra. Call out departures from guidance and respect hard limits.

## Explain and explore

- Research decisions that could change the result. Check first-party product demos, screenshots and docs before marketing pages. Check public engineering material, job posts and repositories for stack clues. Cite links and video timestamps. Separate observed behavior, historical evidence and guesses. Avoid other candidates' solutions.
- Use `consider-contrast` for real choices. Compare credible options against the brief, starter, team conventions, time and reviewer setup. Give a recommendation and the trade-off. Keep mandated choices fixed.
- Draw the user's path, system boundaries and the hardest behavior with `draftably` when permitted, or local diagrams. Show concrete inputs and outputs. Trace a failure or change through the system. For example, what happens to a derived result after deletion? For a CLI, follow one input through validation to output and exit status. Link editable sources and readable exports. Render and inspect them.
- For UI work, use `ui-mockups` to compare clickable HTML variations with shared synthetic data. Vary layout and styling independently. Keep the same selection when switching. Test the key interaction, return path, narrow screen, keyboard and contrast. Share a working preview, explain the differences and record Byron's choice or the authorized default. Keep prototypes separate from implementation.

## Plan and check the brief again

Use `software-design-sleuth` for substantial work. Capture intent, product shape, data ownership, contracts, error behavior and milestones. Start with the smallest end-to-end path that tests the riskiest assumption. Give each milestone requirement IDs, a demo and a pass condition. Include setup and delivery.

Reopen the original sources. Read line by line against the table. Then trace every planned feature back to a row. List omissions, additions and deviations separately. Resolve what the text settles before asking Byron. For remaining decisions give a recommendation and consequence. In planning mode, return the links, scope, decisions and first implementation step here.

## Build, try it and break it

1. Run the starter checks first. Record existing failures. Follow local review rules and run required hazard checks before core changes. Build in small working increments with meaningful commits where permitted. Provide a runnable preview and sample inputs as soon as the main path works.
2. Use the chosen libraries as designed. Inspect actual controls, themes, state updates, validation and persistence. Check for hand-built copies of framework behavior. Use `srcly-code-quality` where supported. Give Byron a short reading order for the critical code.
3. Exercise each row through the real entry point. Derive expected results from the brief. Compare features that must agree across the full accepted set when enumerable. State coverage and limits. For UI, try the flow without coaching, including focus, shortcuts, motion, empty and error states, contrast and mobile widths.
4. Use `break-it` with `codex-review` for core changes under the local review rules. Target the most damaging plausible failures. Try a late read after a save, a retry after partial failure or a restart after a write. Capture steps, expected and observed results, impact and baseline. Fix confirmed in-scope failures. Replay the original probe and rerun affected journeys. Keep unresolved findings visible.
5. Run the documented quick start from a clean directory with reviewer permissions. Use the actual archive or released artifact when available. Verify synthetic sample loading, repeat runs, persistence and cleanup where relevant. Check CI and each platform claimed. Refresh evidence after fixes.

## Prepare the handoff

Keep the required submission format. Fold these into one file for small assignments. Keep extra material private when the format excludes it.

- **README** starts with the shortest verified run path, prerequisites, sample command and expected result. Add a short demo route, screenshots, architecture diagram, test commands, trade-offs, limitations and required disclosures. Link proof by requirement.
- **PROOF.md** uses the same IDs for core and selected extras. Link each claim to a screenshot, sanitized request and response, test, or reproducible measurement. Follow one sample across layers. Record the tested revision. Mark skipped, failed and unverified items honestly. For a visual product, record a short walkthrough of the working build when useful.
- **HOW_I_MADE_IT.md** uses `write-byron-voice`. Start with “I made this by…” and the first reading and diagrams. Show what Byron decided, what the agent did, and how his own skills helped. Include a process diagram, a real rejected alternative and a concrete failure, fix and recheck when available. Verify quotes and authorship. Never invent personal review, time or results.
- **Time and AI use** follow the employer's definitions. Calculate elapsed time from the first request to a named cutoff, including pauses. Distinguish active effort and estimates. Update totals consistently after final fixes. Include only approved, reviewed share links. Check for private data, credentials and inaccessible links in the whole package.
- **Interview prep** stays private. Give Byron a two-minute demo, the key files to open, and likely follow-ups with answers grounded in the code. Cover one trade-off, one failure and what he would change with more time.

Recheck the original submission instructions against the final package. Return the exact artifact, run command, proof links, deviations, open issues and remaining actions. Keep publication, granting access, sending and final submission separate. Act only within explicit authorization for each.
