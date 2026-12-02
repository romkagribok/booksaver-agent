---
stage: plan
bolt: 122-car-reservation-sync
created: "2026-12-02T03:25:00Z"
---

## Implementation Plan: 001-car-reservation-sync

### Objective

Make account sync find upcoming Booking.com car rentals, store them as `product_type='car'`
bookings, list them in `/bookings` and the CLI, and load car pages signed in. No car price check
runs in this bolt: check plans stay hotel-only until bolt 123.

### Deliverables

- **Session bootstrap** (US-286): the transient browser never receives the saved
  `aws-waf-token*` cookies; all other cookies are restored. The WAF SDK host is added to the
  network guard only if staging shows the challenge failing without it.
- **Domain** (US-287, US-288):
  - `domain/car_rental.py` with frozen `CarDepot` and `CarFacts` and their JSON round trip.
    `CarFacts` holds pick-up and drop-off depot (name, city, desk, coordinates), aware pick-up
    and drop-off local date-times, supplier, car class, model, transmission, inclusions and
    payment timing.
  - `ProductType.CAR`.
  - `car_facts` on `Booking`, `ObservedReservation` and `ReservationObservation`.
  - A car eligibility branch: no occupancy needed; every car fact required; refund deadline
    known and after today.
- **Persistence** (US-287):
  - Schema v27 rebuilds `bookings` in the v7 style: `product_type IN ('hotel','car')`, plus
    `car_facts TEXT` that must be NULL for hotels and valid JSON for cars.
  - `account_reservations` gains `product_type` (default `hotel`) and `car_facts`, additively.
  - Reconcile, upsert and projection carry both. Identity and conflict rules branch on product
    type: a car's identity is its reservation URL id.
  - The check plan and `/checknow` skip cars.
- **Reader** (US-288): `GroupedInventoryReader` handles car cards.
  1. It reads the trip page's Apollo `CarReservation` nodes by code.
  2. It follows each confirmed car link in the same tab, through the existing guarded
     navigation (new page kind `car_detail` for `cars.booking.com/my-booking/<digits>`).
  3. It waits for "Your car rental booking" and "Booking number".
  4. It parses by code: booking number, transmission, desk type, inclusions ("Price includes
     …"), payment timing ("Pay now" or "Pay at pick-up"), and the refund deadline ("Full refund
     if you cancel before:").
  5. It returns to the trip.
- **Mapping and coverage:** the raw facts carry `product_type` and `car_facts`, and the payload
  mapper keeps them. Each car read counts as an observed detail, so the coverage proof still
  holds. A failed car read is unresolved, as a failed hotel read is.
- **Surfaces** (US-289): `/bookings` and the CLI `bookings list` render cars as supplier, class
  and model, depot, pick-up and drop-off times, total and refund deadline.

### Mapping onto the generic booking columns

This is ADR-068, written in this bolt.

| Column | Car value |
|---|---|
| `confirmation_id` | Booking number from the reservation page |
| `property_name` | Supplier ("Budget") |
| `property_ref` | Canonical reservation URL `https://cars.booking.com/my-booking/<id>` |
| `check_in` / `check_out` | Local pick-up and drop-off dates |
| `room_type` | Car class ("Premium") |
| `baseline_amount` / `currency` | Apollo `price` (charge minus reward), which matches the page breakdown |
| `refundable` / `refund_deadline` | 1 / the date in "Full refund if you cancel before" |
| `occ_*`, `meal_plan` | NULL |
| `car_facts` | JSON of `CarFacts` |

### Amendments to the requirements

Recorded in requirements.md:

- **FR-2:** car-only facts live in one JSON column checked by the database (valid JSON, required
  for cars, NULL for hotels) and validated by `CarFacts`. Separate columns would touch every
  hotel query for no gain.
- **FR-3:** the refund deadline line on the car page is fixed text, so code parses it and Jev is
  not asked. That saves two Jev calls per car.
- **Shortcut:** a same-day rental (drop-off date equals pick-up date) is not monitored. The
  existing `check_out > check_in` invariant stays. Upgrade if a user needs same-day rentals.

### Dependencies

- Spike facts from 2026-12-01 (inception log). User 4's live rental is used for the staging
  read-back.
- The full test suite; the AI-DLC validators.

### Technical Approach

- Domain first (`CarFacts`). Then persistence and the reader against that contract. Rendering
  last.
- Tests use synthetic fixtures built from the redacted spike text. They never contain real
  booking numbers, names or coordinates.
- Staging: run the deployed-image probe pattern (daemon paused, cloned state, restore trap) with
  the new image to sync user 4. Check the stored car row, then confirm hotel rows are unchanged.
  Run once without the WAF SDK host allowed; add it only if needed.

### Acceptance Criteria

- [ ] `aws-waf-token` cookies are not restored; unit test.
- [ ] Migration v26 → v27 keeps every hotel row and constraint; car rows need `car_facts`; tests.
- [ ] The reader stores a car from fixture trip, Apollo and reservation text, with every fact;
      ineligible when the deadline has passed or a fact is missing; tests.
- [ ] Coverage proof unchanged for hotel-only trips; car trips count cars as observed details;
      tests.
- [ ] Check plans and `/checknow` skip cars; test.
- [ ] `/bookings` and the CLI render a car without hotel fields; tests.
- [ ] Full suite green.
- [ ] Staging sync stores user 4's rental (Budget, Premium, EUR 281.95, deadline 2027-01-25)
      with hotels unchanged.
