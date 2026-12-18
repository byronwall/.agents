# Compare test-removal evidence with srcly

## Use the existing commands

Choose the production function that owns the behavior. A diff that changes only tests may have no changed production function for an automatic sweep to select. Run targeted mutation with `srcly mutate --at` and explicit `--tests` on the old and proposed test selections. Save a receipt for each. Use `--patch` for a regression the built-in operators cannot express, or replay the same known mutation with a different test selection where replay is available.

Use the same production code, runner configuration, srcly build, and fault on both sides. Record the production revision and any test-only changes that affect the comparison. Require a passing unmodified baseline and a control that demonstrates the selected tests reached the function. Verify that the reported failure depends on the behavior under review. A passing replacement can exercise the same lines and still fail to catch the regression.

For example, an original test verifies that a reminder is capped at 60 minutes. A replacement tests only a 15-minute reminder. Both pass against the original function. Removing the cap makes the original test fail and leaves the replacement green. Keep the cap case in the consolidated test.

## Proposed srcly view

In a test-review view, start with two saved receipts and a contract or regression named by the reviewer. Show the production symbol, revision, observed tests, before and after outcomes, and the failing test or runner reason. Compare only the same mutation in each run. Report these cases.

- **Retained detection.** A test in the proposed selection fails for the intended reason.
- **Lost detection.** The original selection catches the mutation. The proposed selection runs successfully against the mutant and misses it.
- **Unverified.** The mutation is missing or unmatched, the baseline or control failed, or the relevant line or test did not run. Expose the reason. Mark missing execution prominently when the old selection caught that case.

Leave tests outside the runner and contracts with incomplete evidence visible. Start with a read-only receipt comparison. Consider automating comparisons only after reviewers have used the results to make real retention decisions.
