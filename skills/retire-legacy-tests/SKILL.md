---
name: retire-legacy-tests
description: Review a proposed deletion or consolidation of existing tests. Show which supported behavior each test protects and what evidence will cover it after the change.
---

# Retire legacy tests

Start with the tests someone wants to remove, merge, or rewrite. Read the owning contract and the real entry point. Follow fixtures, mocks, skips, and setup to see which code executes and which result the assertion actually checks.

Record one row per distinct behavior the old tests cover. Give the actual input, plausible regression, assertion that detects it, and relevant test layer. Name the retained test and its matching case, or give evidence that the behavior is no longer supported. If a behavior still matters and its evidence is partial, repair the test or leave the decision open. Carry unique cases into the retained test before deleting the original. Check layers separately when, for example, a serializer test protects field encoding and a route test proves the route uses the serializer.

## Fit with review and break-it

Use this evidence in the existing review of a test-removal diff. The review should check supported callers and changed contracts, plus what the replacement actually observes. If a proposed cut may leave a reachable behavior unprotected, give the break-it pass the action, entry point, and expected result. Use an existing candidate when it covers the same failure. Return any new behavior break to the review findings and any unprotected case to the test gaps.

Run the retained and affected tests at the target revision. If test sensitivity is uncertain, use the same controlled failure with the old and new test selections. A replacement needs to fail for the expected reason while the unmodified code passes. Record unexplained baseline failures, skipped runners, and unsupported entry points as gaps in evidence.

## Use srcly when it is available

Use references and test discovery to find candidate tests by symbol and caller. A reference or executed line identifies a place to look. The failing assertion or observed outcome establishes what the test detects. For the receipt workflow and a proposed test-review view, read [Comparing srcly receipts](references/srcly.md). The reviewer owns the decision to retain or remove a test.
