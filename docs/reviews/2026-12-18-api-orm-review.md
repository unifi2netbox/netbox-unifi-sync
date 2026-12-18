# API and ORM reliability review — 2026-12-18

This extends the focused credential review using Agency Agents' Code Reviewer,
Backend Architect, API Tester and Technical Writer perspectives. Source:
[Agency Agents](https://github.com/msitarzewski/agency-agents/tree/dca2ec4dfad654e7e0b355786aa79566ecdeb7d1).
The definitions were used as reference material by one assistant. No agent
installer or global configuration changes were needed.

## Review scope

Inspected the UniFi request and collection clients, resource mutation contracts,
retry parsing, ORM lookup handling, permission helpers, job enqueue checks,
orchestrator configuration grouping and the preflight boundary. Changes address
confirmed failures in the first four areas. This is not a claim that every file
or every Agency Agents specialty has been independently audited.

## Confirmed defects and code changes

1. UniFi requests represent exhausted network failures with `statusCode: 0`.
   BaseResource previously accepted that payload as success, including returning
   `True` from delete. Resource response extraction now rejects this sentinel;
   genuine empty successful responses remain supported.
2. Integration API collection loops stopped at a short page even when
   `totalCount` reported remaining records. Both site discovery and resource
   discovery now share pagination decisions that prefer valid total counts.
   Invalid or absent page-limit metadata falls back to the requested page size;
   empty pages always terminate, including with stale total counts.
3. Retry parsing accepted `NaN` and infinity. These values could reach backoff
   calculations and sleep. Non-finite values now use the existing default, as
   invalid and below-minimum values already did. Valid finite values are retained.
4. ORM `get`, `filter` and `all` converted query failures into absence. This
   made database outages or pool exhaustion indistinguishable from missing
   objects and could trigger unnecessary creation attempts. They now re-raise
   the original exception. A primary-key DoesNotExist still returns None;
   successful empty filtered results retain their existing contract.

## Validation and operational impact

Regression tests failed before the fixes and pass afterward. Coverage includes
write failures, successful empty deletes, site and device pagination, malformed
page metadata, stale totals, finite/non-finite retry settings, query failure
propagation and genuine missing primary keys. Full pytest, Ruff, Bandit at the
CI threshold and whitespace checks were run.

ORM callers may now report errors previously hidden as empty results. This is
intentional: callers decide how to recover from an explicit failure. This does
not guarantee every sync stage aborts on every database error. No schema change,
cleanup execution, dependency upgrade or UniFi write was performed for testing.
No live NetBox/UniFi environment was available; the existing live placeholder
remains skipped. UI behavior, load performance and production readiness are
not certified by these unit tests.

The earlier log-redaction correction remains a separate change in PR #42.
Release/version changes remain in PR #41. This review does not merge or publish
those changes.
