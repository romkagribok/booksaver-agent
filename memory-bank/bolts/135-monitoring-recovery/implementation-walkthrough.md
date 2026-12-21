---
bolt: 135-monitoring-recovery
stage: implement
created: "2026-12-21T01:33:05Z"
---

# Implementation walkthrough

## Summary

Scheduled coverage and daily allowance now survive restart. A conclusive negative
is distinct from incomplete evidence throughout monitoring and delivery.

## Structure overview

Coordinator admission controls both the regular and retry path. SQLite records
expected work before browser execution and preserves the original observations.

## Completed work

- [x] `monitor/search_check_job.py`, `domain/check_result.py` and `domain/offer.py` distinguish evidence quality.
- [x] `daemon/check_coordinator.py` and `cli/commands.py` isolate checks and schedule retry work.
- [x] `infrastructure/persistence/` tracks coverage, quotas, revisions and savings.
- [x] `domain/monitoring_stall.py` and `infrastructure/telegram/plain_text.py` explain outcomes.

## Key decisions

ADR-075 bounds follow-up work through the same process and browser gate.

## Deviations from plan

None.

## Dependencies added

None.

## Developer notes

Use a pre-upgrade backup for rollback. Schema 29 adds typed evidence to history.
