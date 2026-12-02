---
stage: test
bolt: 122-car-reservation-sync
created: "2026-12-02T04:17:01Z"
---

## Test Walkthrough: 001-car-reservation-sync

### Summary

- Unit and integration suites are green.
- On staging (the home server, a cloned copy of production, the new image, data volume
  read-only), sync stores user 4's live Malpensa rental with every fact.
- Both users' hotel rows are identical before and after.
- Two return-navigation defects were found on staging and fixed.

### Automated Tests

| Area | File | Result |
|---|---|---|
| Parser, eligibility, cookie filter, page kind, car-fact attach | `tests/unit/test_car_reservation_facts.py` | 19 passed |
| Reader car pass, Apollo missing, cancelled car not opened, slow return | `tests/unit/test_grouped_inventory_reader.py` | passed |
| History return from a car page | `tests/unit/test_inventory_history_resolution.py` | passed |
| v27 migration, fresh versus migrated schema, reconcile, no car and hotel merge, check plan skips cars | `tests/integration/test_car_bookings_persistence.py` | 6 passed |
| `/bookings` car rendering | `tests/unit/telegram/test_commands_readonly.py` | passed |
| Full suite on the rebased branch (`pytest -n 8`) | all | 2691 passed, 1 skipped |
| `ruff check src tests`, `mypy src` | | clean |

### Staging

Each run used the kit in `/opt/srv/carstage-20261202`: the daemon was paused with a restore
trap, the new image ran on cloned state with no notifiers, and the daemon was restored healthy
each time.

| Run (UTC) | Image | Result |
|---|---|---|
| 03:58–04:01 | fe46462 | Car stored eligible with every fact; hotels unchanged. User 4's sync was incomplete (`trip_return`). |
| 04:04–04:08 | c980174 (waits on the target after a slow return) | Still `trip_return`. |
| 04:09–04:10 | c980174 plus diagnostics | History root → trip → car page was fine; the history resolver rejected a car page as the return source. |
| 04:12–04:16 | 4881d5f (resolver accepts `car_detail`) | Users 4 and 1 both complete; car eligible and monitored; hotel reservations and bookings identical to production. |

Stored car (redacted):
- Budget · Premium (Alfa Romeo Stelvio or similar), automatic, pay now, includes Snow Chains;
- pick-up Milan Malpensa Airport (On Airport - Desk in Terminal), 2027-01-27 22:00 +01:00;
- drop-off same airport, 2027-02-01 18:30 +01:00;
- EUR 281.95, refund deadline 2027-01-25.

The WAF SDK host was not needed for reservation pages. Bolt 123 found that the car search's
results do need it, and allowed only that host (ADR-069 amended).

### Acceptance Criteria Validation

- ✅ `aws-waf-token` cookies are not restored.
- ✅ Migration keeps hotel rows and constraints; car rows need `car_facts`.
- ✅ Reader stores a car with every fact; it is ineligible when the deadline has passed or a fact
  is missing.
- ✅ Coverage proof holds; car trips count cars as observed details; staging syncs are complete.
- ✅ Check plans and `/checknow` skip cars.
- ✅ `/bookings` and the CLI render a car without hotel fields.
- ✅ Full suite green.
- ✅ Staging stores user 4's rental (Budget, Premium, EUR 281.95, deadline 2027-01-25) with
  hotels unchanged.

### Issues Found

- `return_to` stepped back a second time from an already reached trip page. Fixed: it now waits
  on the target.
- The history resolver did not accept a car page as the return source. Fixed: `car_detail` is
  allowed.

### Notes

The production read-back happens after release, together with bolts 123 and 124 (no car saving
before car alerts exist).
