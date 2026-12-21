---
stage: test
bolt: 134-car-deal-price
created: "2026-12-21T01:45:20Z"
---

# Test report for car deal evidence

## Local checks

- 265 focused car, persistence, notification and executor tests passed.
- Full Python suite passed with 2,937 passes and one skip.
- Ruff, strict mypy, CLI help and 16 validator tests passed. AI-DLC validation reported
  no errors or status inconsistencies. The 471 historical warnings match baseline.

## Acceptance evidence

- [x] `tests/unit/test_car_deal_price.py` covers both synthetic breakdowns, ambiguous
  dollars, conflicting extra amounts, contradictory notices, misleading captions,
  percentage consistency, extreme EUR mismatches and capitalized footers.
- [x] `tests/unit/test_car_price_runtime.py` covers stale links, missing or clipped
  readings, changes to components and terms, 25 polls and late authentication stops.
- [x] `tests/integration/test_car_terminal_alerts.py` runs the actual projection
  offline in Chromium. A quotation cut inside a number produces extraction failure
  without a saving or fake notification. SQLite traces retain only closed reasons.
  A cheaper strict quote still routes two verified terminal alternatives separately.
  Time and budget stops during confirmation remain distinct failures.

See [staging evidence](staging-investigation.md) for fresh read-only observations.
The full suite used the final local source. No service was deployed.

## Residual risks

An exact link check can reject future redirects. Two complete samples add a polling
interval and can miss a late load. Unrecognized currencies, captions, clipped pages
and inconsistent conversions remain inconclusive. The check does not infer exchange
rates, inspect checkout, increase limits or change slot scheduling.

See the [integrated staging and upgrade results](../../operations/incidents/2026-12-20-reservation-monitoring.md) for subsequent verification.
