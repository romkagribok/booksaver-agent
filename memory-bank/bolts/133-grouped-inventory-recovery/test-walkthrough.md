---
stage: test
bolt: 133-grouped-inventory-recovery
created: "2026-12-21T01:36:16Z"
---

# Local verification

## Summary

- Full Python suite before the final locale-alias correction passed 2,934 tests. One
  Linux subreaper test was skipped on macOS. No percentage coverage was measured.
- After reproducing a conflicting cancellation across two languages, the reader now
  combines status claims by route ID and prevents duplicate links from proving coverage.
  The final focused run passed 733 tests including both added alias regressions.
- Ruff passed over source and tests. Strict mypy passed on 123 files. The 16 validator
  tests passed. Repository validation reported no errors and 471 existing warnings.

## Tests and outcomes

- [x] `tests/unit/test_grouped_inventory_recovery.py` — seven fresh observations for
  ready or delayed data. Five for permanent cache absence. Six for a withdrawn node,
  absent first node, or one unready hotel, desktop view or car. Every skipped detail
  prevents complete coverage. A failed return or changed trip stops the worklist.
  Checks include the shared retry allowance, 25-target cap and host interruption.
- [x] `tests/unit/test_grouped_inventory_reader.py` — original traversal, alias status,
  partial cancellation, history and root proof behavior.
- [x] `tests/unit/test_grouped_inventory_runtime.py` — original focus, metered history
  source binding and terminal precedence over buffered data.
- [x] `tests/unit/test_inventory_snapshot_reader.py` — atomic source, tab, CDP session,
  target, shape and size checks. Raw observations stay out of diagnostics.
- [x] `tests/unit/test_car_reservation_facts.py` — route binding, conflicting duplicate
  totals, missing offsets and impossible dates.
- [x] Existing root coverage, link and history resolution, reconciliation authority,
  account sync and agentic persistence tests passed in the focused run.

A separate local Chromium replay disabled network and service workers. It exercised
the combined JavaScript against an invented document, including a delayed nested
store, reference resolution, unrelated driver field omission, malformed and oversized
stores and 26-node rejection.

## Limits

No production, staging, real account, model calls or release actions in this track.
The incident counts are reproducible locally. Live timing and cache shapes remain
unverified. The guard intentionally stops when the group cannot be proven unchanged.

See the [integrated staging and upgrade results](../../operations/incidents/2026-12-20-reservation-monitoring.md) for subsequent verification.
