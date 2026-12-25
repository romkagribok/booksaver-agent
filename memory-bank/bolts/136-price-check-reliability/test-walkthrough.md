---
stage: test
bolt: 136-price-check-reliability
created: "2026-12-25T02:35:03Z"
---

# Test walkthrough

## Summary

- **Tests**: full suite passes (3,032 passed, one Linux-only test skipped); Ruff and mypy clean
- **Live**: one complete scheduled batch for the affected account on cloned state, candidate image

## Test files

- [x] `tests/unit/browser/test_jev_price_executor.py` - seven exact tax sums, sixteen unclear statements, guests, rooms, confidence
- [x] `tests/unit/daemon/test_inventory_job_limits.py` - the seventh booking gets a full allowance; spend never resets
- [x] `tests/integration/test_grouped_confirmation_dom.py` - the current cancelled rental page in Chromium
- [x] `tests/unit/test_monitoring_stall.py`, `tests/integration/test_monitoring_recovery.py` - one-off failures stay silent, no availability never alerts, wording

Tests that encoded the shared allowance and first-failure alert were changed to the new rules.

## Live replay, 2026-12-25T02:26Z to 02:34Z

The production database and encrypted sessions were copied into a throwaway container. The volume
was mounted read-only, the Telegram token was a dummy and sends were captured. Same code as this bolt.

| | Production before | Candidate |
|---|---|---|
| Sync | incomplete, one page unresolved | complete, cancelled rental retired |
| Four hotels | no price since 2026-12-20 | verified; all 124 rates all-in |
| Fifth hotel | limit exhausted before loading | no availability, conclusive |
| Two rentals | verified | verified |
| Problem alerts | seven open notices | none sent; no notice left open |

The other two accounts were replayed at 02:35Z to 02:38Z. Production ran its own scheduled batch for
one of them at the same time, with the same outcome as the candidate (no availability). The other
has no active reservation; its sync completed.

The batch took 442 seconds. One calculated total came within
0.3% of what was paid for the same kind of stay, which supports the arithmetic.

## Acceptance criteria validation

- ✅ US-336, US-337, US-338 and US-339: unit, browser and live evidence above
- ✅ Production read-back: three scheduled batches with no failure, in the [release record](../../operations/releases/f790e2f-price-check-reliability.md)

## Notes

One replay cannot show every layout. Unclear tax statements still end as unverified by design.
