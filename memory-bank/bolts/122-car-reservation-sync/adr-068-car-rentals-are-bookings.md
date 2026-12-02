---
id: ADR-068
status: accepted
created: 2026-12-02T03:45:00Z
bolt: 122-car-reservation-sync
---

# ADR-068: A car rental is a booking; its own facts sit in one checked JSON column

## Context

The owner wants Booking.com car rentals monitored like hotels: "a car is also a booking". Every
table linked to a booking (check history, savings, Jev runs, comparisons) is keyed on
`bookings`. A car has a supplier, depots, local times, a class and terms instead of a property,
rooms and guests.

## Decision

- **One table.** `bookings.product_type` allows `car`, and the generic columns mean the same
  thing for both products:

  | Column | Car value |
  |---|---|
  | `property_name` | Supplier |
  | `property_ref` | Reservation URL |
  | `check_in` / `check_out` | Local pick-up and drop-off dates |
  | `room_type` | Car class |
  | Total, currency, refund deadline | As for hotels |

- **Car-only facts.** Depots, local times with offset, model, transmission, inclusions and
  payment timing live in `car_facts`. The database requires it to be valid JSON for cars and NULL
  for hotels. The `CarFacts` domain type validates it.
- **Code reads car pages; Jev does not.** The trip page's Apollo `CarReservation` and the car
  reservation page's fixed labels give every fact, including the refund deadline ("Full refund if
  you cancel before:"). An unrecognised page leaves the rental ineligible.
- **Car pages are part of the inventory.** `cars.booking.com/my-booking/<digits>` is the page
  kind `car_detail`. It is reached only from a trip card through the existing guarded same-tab
  navigation, and it counts toward the sync's coverage proof like a hotel page.

## Consequences

- Hotel queries and constraints are unchanged. Car-aware code branches on `product_type`.
- No extra Jev cost for car discovery.
- Same-day rentals keep unknown dates and are not monitored (shortcut).
- A new product type needs its own facts type and reader. US-016's per-product equivalence is
  realised for cars in ADR-070.

## Alternatives

- **Separate car tables:** they would duplicate every booking-linked table.
- **Nullable car columns on `bookings`:** they touch every hotel query.
- **Jev reading car pages:** it costs more and is less exact than fixed labels.
