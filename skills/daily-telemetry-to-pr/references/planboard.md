# Run the loop in Planboard

## Publish one routine report

Run collection from an existing scheduler. Planboard displays the routine and records decisions. Register the routine in the workspace and use its routine publisher. Publish a run ID for the observation window, time with time zone, actual producer revision, summary, and recommendations. A row needs an ID, title, evidence, and optionally the ID of an existing open task. Keep the report and its matching inventory together. If delivery stops partway, retry the identical input.

Use the finding ID to join history across runs. Planboard keys each recommendation occurrence by routine, run, and recommendation ID, so publishing the same ID tomorrow creates another decision. Keep tracked repeats in the summary with the latest evidence and task or PR link. Emit a new recommendation when there is a new decision, such as a material escalation or a recurrence after verified recovery. Record incomplete collection as a coverage gap.

## Work the recommendation

1. Read the daily report in **Routines**. Decide actionable rows there or in **Needs you**. Set the destination under **Up next in** to the open owning task when one exists.
2. **Queue work** creates an Up next note linked to the exact recommendation. It goes to the chosen task or to **No task**. The owner or agent who picks it up checks current impact, links existing work, or creates a work item when authorized.
3. The task and any authorized PR carry the finding ID and a completion check. Once the change is serving, verify it against the next comparable production window. Record that result on the task and in the next digest.

**Give feedback** records a comment while leaving the decision open. Review recurring feedback separately. Route a missing signal or a misleading query to a telemetry PR. Route a workspace routine prompt change through Planboard’s instruction proposal and approval flow. Check the first report that declares the applied revision.

For example, publish one recommendation to fix a retry that loses progress and one to split failures from cancellations in the dashboard. Once the retry fix has an active task, show its next-day count in the summary and leave the existing task as the action.
