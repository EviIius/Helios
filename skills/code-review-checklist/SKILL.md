---
name: code-review-checklist
description: A prioritized checklist for reviewing a diff — correctness, security, contracts, edge cases — with the discipline of verifying findings before reporting them. Use when reviewing any code change.
---

# code-review-checklist

## Order of hunting (highest value first)

1. **Correctness**: inverted/off-by-one conditions, wrong operator, unhandled null/None, error paths that swallow or mis-map failures, resource leaks (files, connections, locks), concurrency on shared state.
2. **Security**: any external input reaching a sink (SQL, shell, path, HTML, deserializer) without sanitization; missing authorization (object-level, not just login); secrets or PII in code/logs.
3. **Contract breakage**: changed function signatures/behavior — grep every caller; serialization/API shape changes — check consumers and stored data; config/env changes — check every environment.
4. **Edge cases**: empty, enormous, unicode, duplicate, concurrent, clock/timezone, and "the external call failed" for every external call.
5. **Tests**: does new behavior have a test that would fail without the change? Do changed tests still test anything?
6. **Maintainability** (only after the above): duplication of existing helpers, misleading names, dead code.

## Discipline

- Read the *surrounding* code, not just the hunks — most real bugs live in the interaction between the change and what didn't change.
- Verify every finding by tracing the actual code path; report a concrete failure scenario (input/state → wrong outcome) or don't report it.
- Rank findings by severity; never flatten blockers and nitpicks into one list.
- Clean code gets a clean verdict — inventing findings to look thorough destroys trust in every future review.
