---
stage: test
bolt: 132-car-offer-coverage
created: "2026-12-17T15:07:56Z"
---

# Local test report

## Evidence

All checks used synthetic pages, local browser fixtures, fake notification channels and
temporary SQLite stores. No production check, live Booking.com visit or delivery was requested.

- [x] `tests/unit/test_car_terminal.py` covers exact and changed terminal names, other airports,
  ambiguous names and every retained rental rule.
- [x] `tests/unit/test_car_deal_price.py` covers single totals, conflicting totals, currency
  evidence, and reward arithmetic.
- [x] `tests/unit/test_car_price_runtime.py` covers class and page limits, card and deal
  disagreements, cancellation, contradictory terms, authentication and unread pages.
- [x] `tests/integration/test_car_terminal_alerts.py` exercises validation, transient alerts,
  recipient resolution, local traces, SQLite history and Telegram completion.
- [x] `tests/unit/test_browser_executor.py` verifies the updated evidence contract and the
  absence of car data on a hotel offer.

## Incident replay

For a synthetic EUR 281.95 baseline, an exact EUR 265.18 deal created a single EUR 16.77
savings record. A T2 offer showed USD 202.29 less a USD 10.11 Booking reward and an explicit
USD 192.18 total with Booking's EUR 179.87 equivalent. The traveler received a separate EUR
102.08 potential difference. A third terminal at EUR 270 also generated a notice for EUR 11.95
even though the same-desk deal was cheaper. No terminal option entered the savings table.

The fixture adds the required transmission, mileage, desk type and snow chains, which the
reported checkout screenshot alone could not establish. This replay tests the new behavior.
The original trace still cannot prove which alternative cards appeared.

## Local gates

- [x] 245 focused car, savings and Telegram tests passed, including a previous saving retained
  across an incomplete check and the exact threshold case.
- [x] The first full run exposed a stale field list in the executor contract test. Updated the
  list and checked that hotel validation contains no car evidence. All 73 executor tests passed.
- [x] Ruff, strict mypy, CLI help with the worktree source path, and all 16 validator tests passed.
- [x] Final full Python suite passed with 2837 passing tests and 1 skipped.
- [x] A 60-card local replay emitted two alternatives and one strict notice. The serialized
  validation event was 13,663 bytes. Untrusted depot text and URLs were absent.

## Limitations

The original search cannot be replayed from historical production logs. No app-only price,
deployed behavior or real notification delivery was tested. This is local construction evidence.
