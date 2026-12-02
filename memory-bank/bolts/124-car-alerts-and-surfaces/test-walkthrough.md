---
stage: test
bolt: 124-car-alerts-and-surfaces
created: "2026-12-02T05:34:00Z"
---

## Test Walkthrough: 003-car-alerts-and-surfaces

### Automated Tests

| Area | File | Result |
|---|---|---|
| Car alert (subject, car lines, desk and times, signed-in and Genius, charge note, no hotel words or URL), display name | `tests/unit/test_car_alerts.py` | 2 passed |
| Stall watch names the car | `tests/integration/test_car_bookings_persistence.py` | passed |
| Full suite | all | 2723 passed, 1 skipped (after updating one expectation for the charge note) |

### Staging: the whole intent, release candidate aeba593

| Run (UTC) | Result |
|---|---|
| 05:28–05:31 | User 4 sync complete; the car check ends `no_equivalent_offer` with "No equivalent car rental is on offer from the same supplier." (50 cards, 12 plausible, deal rejected for missing snow chains). The search page shows no sign-in button (signed in). User 1's sync failed `navigation_failed` while returning to the root page; hotel rows were unchanged. |
| 05:32–05:33 | User 1 rerun: complete, 3 reservations. The earlier failure was a one-off Booking navigation error, on a path this intent does not change. |

### Acceptance Criteria Validation

- ✅ Car alert names the car and terms, has no URL and no hotel words, and notes the charge
  currency.
- ✅ `/checks`, `/savings` and `/checknow` name the car (`display_name`).
- ✅ Stall and recovery notices name the car.
- ✅ Hotel texts unchanged (existing tests pass).
- ✅ Full suite green; staging of the whole intent done.
