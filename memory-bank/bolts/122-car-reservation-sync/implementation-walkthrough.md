---
stage: implement
bolt: 122-car-reservation-sync
created: "2026-12-02T03:51:45Z"
---

## Implementation Walkthrough: 001-car-reservation-sync

### Summary

Account sync now opens confirmed car cards, reads each rental by code from the trip page's Apollo
data and the car reservation page, and stores it as a `product_type='car'` booking with its car
facts in a checked JSON column. Car pages load signed in because the login's WAF token is no
longer replayed. `/bookings` and the CLI list show cars in car words. Price checks still skip
cars until bolt 123.

### Structure Overview

The car path runs beside the hotel path at every layer:

- **Domain:** `CarFacts`.
- **Reader:** `read_cars`, after the hotel details of each trip.
- **Facts:** `car_reservation_facts` parser.
- **Executor:** `_with_car_facts`, after the provider-payload mapping.
- **Persistence:** v27 schema, with `product_type` and `car_facts` carried through reconcile and
  projection.
- **Rendering:** a car branch in `/bookings`.

### Completed Work

- [x] `src/booksaver/domain/car_rental.py`: `CarDepot` and `CarFacts`, with validation, the JSON
  round trip and a user-facing label.
- [x] `src/booksaver/domain/value_objects.py`: `ProductType.CAR`.
- [x] `src/booksaver/domain/account_sync.py`:
  - `product_type` and `car_facts` on observations;
  - the car eligibility branch (no occupancy; car facts and a future refund deadline required);
  - two new eligibility reasons.
- [x] `src/booksaver/domain/inventory_executor.py`, `src/booksaver/domain/models.py`: `product_type`
  and `car_facts` on observed reservations, and `car_facts` on bookings.
- [x] `src/booksaver/application/inventory_executor.py`: carries both fields through mapping and
  merging. Car and hotel readings never merge.
- [x] `src/booksaver/infrastructure/browser/session_bootstrap.py`: drops `aws-waf-token*`
  cookies before the browser starts (ADR-069).
- [x] `src/booksaver/infrastructure/browser/car_reservation_facts.py`:
  - the Apollo `CarReservation` reader script and index;
  - the code parser for the reservation page (booking number, depot and desk, transmission,
    inclusions, payment timing, refund deadline). Driver details are never kept.
- [x] `src/booksaver/infrastructure/browser/inventory_traversal.py`: page kind `car_detail` for
  the exact `cars.booking.com/my-booking/<digits>` route.
- [x] `src/booksaver/infrastructure/browser/inventory_link_resolution.py`: resolves a car link
  only from a trip page, with the same anchor-chain proof as hotel links.
- [x] `src/booksaver/infrastructure/browser/grouped_inventory_reader.py`:
  - car targets come from Jev's `other_active` class or "Confirmed";
  - `read_cars` follows, parses and returns;
  - car readiness;
  - non-hotel counting excludes cars that were read.
- [x] `src/booksaver/infrastructure/browser/browser_use_inventory_executor.py`: `_with_car_facts`
  marks grouped car pages and attaches their facts.
- [x] `src/booksaver/infrastructure/persistence/schema.sql`, `sqlite_store.py`:
  - schema v27 (bookings rebuild, additive `account_reservations` columns);
  - reconcile, merge, projection and row mapping for cars;
  - a product-type conflict rule.
- [x] `src/booksaver/monitor/user_limits.py`, `src/booksaver/daemon/check_coordinator.py`:
  scheduled plans and `/checknow` skip cars (shortcut until bolt 123).
- [x] `src/booksaver/infrastructure/persistence/monitoring_stall.py`: cars are excluded from stall
  notices until they are checked (bolt 124 revisits this).
- [x] `src/booksaver/infrastructure/telegram/plain_text.py`, `commands_readonly.py`: car lines in
  `/bookings` and labels for the new reasons.
- [x] `src/booksaver/cli/commands.py`: car label in `bookings list`.

### Key Decisions

- **One JSON column for car facts:** hotel queries stay untouched (ADR-068).
- **Code, not Jev, reads car pages:** the labels are fixed and the data is structured, so this is
  cheaper and exact.
- **`car_detail` page kind instead of a parallel navigation path:** car pages reuse the
  snapshot, history-return and anchor-proof machinery.
- **Do not replay the WAF token:** this is the spike's root cause. CAPTCHAs are never solved
  (ADR-069).

### Deviations from Plan

- The persistence part was implemented by a delegated worker against the domain contract, then
  reviewed.
- `/checknow` still lists a car in its picker. Selecting it reports the car as unavailable. Bolt
  123 makes it a real check.
- The WAF SDK host was not added to the guard. Staging decides whether it is needed.

### Dependencies Added

None.

### Developer Notes

Fixtures in `tests/unit/car_fixtures.py` are invented and follow the spike's page shape. Driver
lines are included so that a test proves they never leave the parser.
