---
stage: test
bolt: 135-monitoring-recovery
created: "2026-12-21T01:41:02Z"
---

# Monitoring recovery test report

## Summary

The local suite reported 2,929 passing tests and one skipped Linux-only subreaper qualification on macOS. Targeted monitoring and migration checks passed
230 tests. Ruff and mypy passed across 124 source files. The CLI help smoke check
passed. All 16 validator tests passed. No coverage percentage was measured.

## Test files and acceptance

- [x] `tests/unit/monitor/test_agentic_search_check_job.py` and
  `test_price_validation_diagnostics.py` cover negative, mixed and unverified evidence.
- [x] `tests/integration/test_savings_repo.py` confirms prior opportunity preservation
  including timestamps and invalidation by proven negatives.
- [x] `tests/unit/daemon/test_check_coordinator.py` and `tests/unit/test_monitoring_stall.py`
  cover the 24-hour threshold, fresh recoveries, stale results and owner privacy.
- [x] `tests/integration/test_monitoring_recovery.py` exercises partial five-then-three
  coverage with all seven rows accounted for, two cars left unseen, four unverifiable
  hotels and one unavailable. A complete seven-row run separates timeouts from exhausted
  allowances. Exceptions before and after history commit preserve exactly one result per
  attempted reservation. Failed delivery leaves later recipients reachable.
- [x] The same integration suite covers restart, two and four hour delays, contention,
  target-only fresh synchronization, changed revisions, expiry, daily limits, access,
  interrupted claims, scoped purge and upgrade from populated schema 28.
- [x] Existing migration tests now expect schema 29. Two older identity tests initially
  stopped at version 28. Their corrected bounds follow the schema constant.

## Limits

All incident reproductions used synthetic observations, private disposable SQLite
databases and captured notices. No live account or external delivery was exercised.
No changes were made to inventory discovery or car extraction. Results are local to
this worktree. Revalidate the integrated tree before release.

See the [integrated staging and upgrade results](../../operations/incidents/2026-12-20-reservation-monitoring.md) for subsequent verification.
