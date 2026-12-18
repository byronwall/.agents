---
name: daily-telemetry-to-pr
description: Run a daily production telemetry review that turns evidence into tracked product fixes and improvements to the telemetry itself. Use for an observability routine, a dashboard findings digest, or follow-through from telemetry to pull requests.
---

# Daily telemetry to PR

## Collect and compare

Use the project's approved read-only telemetry sources, previous good run, and planning board. Define the day and time zone, production scope, comparison window, and expected sources. Set a repeatable short window for new findings and a wider one for trends. Assign one run ID per scheduled window. Retry delivery with the same ID and identical report. Use a new, linked ID to correct a published report.

Check collection coverage first. Record missing panels, failed queries, delayed data, and scope changes. Compare rates with their denominators and separate no traffic from missing observations. Record missing coverage as an incomplete run. Reserve a quiet verdict for a completed collection. Keep raw traces and sensitive payloads in their approved locations.

Group repeat events by a stable signature such as operation, failure category, and affected component. Verify one representative trace or raw record before treating a cluster as a cause. Record the affected user action, impact, cohort, serving revision if known, latest occurrence, and change since the comparable run. Keep the same finding ID across runs and track recurrence after a fix.

## Triage and route

- **Production fix.** Identify the user-visible failure and reachable path. Rank it by impact, breadth, and trend. Give the owner a reproduction or the next observation that distinguishes likely causes.
- **Telemetry improvement.** Identify the decision the current signal cannot support. Propose the smallest useful change to an event, metric, query, or dashboard. Check whether filters, grouping, correlation, units, sampling, or missing-data handling caused the gap. Keep dimensions bounded and payloads safe to retain.
- **Watch or existing work.** Link the finding to its current owner or task. Preserve new counts or affected scope without creating another task. Give a watch item a condition that would change its priority.

Put new decisions on the planning board. Keep repeats, watches, and progress on tracked work in the digest unless the new evidence changes what someone should do. Include the finding ID, evidence, next step, an existing task or PR when available, and a check for closure. For the specific handoff in Planboard, read [Planboard routine setup](references/planboard.md).

## Close the loop

When authorized to implement, link the PR to the finding and its task. For a production fix, verify the failing path and the desired outcome. For a telemetry change, show that a known success, failure, and missing-data case each produce the expected signal or dashboard result. Review and deploy through the project's normal process.

After deployment, compare the same slice and time window on the serving revision. Confirm affected traffic is present, since a quiet window alone cannot prove a fix. Mark the finding resolved when that check passes. Carry findings with incomplete evidence forward. Feed repeated manual investigation, noisy signatures, and ambiguous dashboards into the next run as telemetry improvements.

For example, a document export cluster may need a retry fix. If the dashboard groups job failures and user cancellations together, create a separate telemetry improvement to split them and verify the distinction on the next run.
