---
name: benchmark-frontend-change
description: "Measure a frontend performance difference between two revisions with repeated comparable runs. Use to validate a reported slowdown or benchmark a proposed change."
---

# Benchmark frontend change

Choose one user action and name the response boundary. For example, measure from selecting a filter to the first frame that shows its new results. Record the data size, the state required to repeat the action, and the difference that would matter to the user.

Run comparable production builds where possible. Record revision, browser, machine, feature flags, and input data. Isolate the builds so they cannot share persisted state by accident. Pair or alternate runs to limit the effect of background load. Measure cold starts separately from repeated interactions. Record individual samples and failures. Keep completed durations separate from failures and timeouts. Check that both builds produce the expected result.

For matched runs, compare the paired differences and show their spread. For other runs, show each version’s distribution and variation. Use a summary suited to the sample size. Keep individual samples visible when there are too few to estimate a tail percentile. Call the result inconclusive when it cannot support a difference of the size you set out to detect.

Use a trace from a representative pair to locate the likely cost. Check the proposed cause by turning off that work or changing one relevant variable. Record whether the effect follows the change. Deliver the measured result, the conditions, and the evidence for any attribution.
