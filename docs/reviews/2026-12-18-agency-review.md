# Agency Agents code review — 2026-12-18

## Method and source

This review uses [Agency Agents](https://github.com/msitarzewski/agency-agents)
as reference material, following its README's “Use as Reference” option.
The inspected upstream revision is
`dca2ec4dfad654e7e0b355786aa79566ecdeb7d1`.
No installer was run, no global agent settings were changed, and the plugin
has no new dependency on the prompt collection.

The repository's CONTRIBUTING.md and AGENTS.md remain authoritative. Relevant
review perspectives were adapted from these upstream definitions:

- [Code Reviewer](https://github.com/msitarzewski/agency-agents/blob/dca2ec4dfad654e7e0b355786aa79566ecdeb7d1/engineering/engineering-code-reviewer.md): correctness, security and actionable findings.
- [Backend Architect](https://github.com/msitarzewski/agency-agents/blob/dca2ec4dfad654e7e0b355786aa79566ecdeb7d1/engineering/engineering-backend-architect.md): shared logging and audit boundaries.
- [API Tester](https://github.com/msitarzewski/agency-agents/blob/dca2ec4dfad654e7e0b355786aa79566ecdeb7d1/testing/testing-api-tester.md): credential handling and failure-path regressions.
- [Technical Writer](https://github.com/msitarzewski/agency-agents/blob/dca2ec4dfad654e7e0b355786aa79566ecdeb7d1/engineering/engineering-technical-writer.md): document actual behavior and limitations.
- [Reality Checker](https://github.com/msitarzewski/agency-agents/blob/dca2ec4dfad654e7e0b355786aa79566ecdeb7d1/testing/testing-reality-checker.md): require evidence for claims. Its frontend screenshot procedures do not validate this text-processing change.

These were review perspectives used by one assistant, not independently executed
specialist agents. Unrelated catalog divisions were excluded. This is a focused
review of credential redaction and its callers, not certification of every file,
API endpoint, performance target or live deployment.

## Confirmed finding and correction

The shared sanitizer stopped at whitespace or punctuation even when a password
was quoted. For example, `password="first second third"` became
`password="[REDACTED] second third"`. It also left Basic authorization values
visible. The sanitizer is used by sync log formatting and audit text handling.

Quoted credentials are now matched before the unquoted-token rules. Complete
values, including whitespace, commas, ampersands and escaped quotes, are
redacted while surrounding diagnostic text remains available. Authorization
redaction now includes Basic alongside Bearer and Token. Final rendered
tracebacks are covered by regression tests as well.

This remains a best-effort text sanitizer for recognized credential fields,
not encryption or a guarantee that arbitrary text contains no secrets. Existing
logs and audit records are not rewritten. Avoid placing secrets in log messages.

## Validation and limitations

Five new cases failed before the correction. Tests cover both quote styles,
escaped quotes, separators, Basic authorization, preservation of adjacent fields
and final traceback formatting. The full pytest suite, Ruff and diff whitespace
checks pass. The existing live-NetBox placeholder remains skipped; no live
NetBox/UniFi integration, UI, load testing or production cleanup was performed.
