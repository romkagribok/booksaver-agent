---
id: 003-sync-reads-car-rentals
unit: 001-car-reservation-sync
intent: 044-car-rental-checks
status: complete
priority: must
created: "2026-12-02T02:47:58Z"
assigned_bolt: 122-car-reservation-sync
implemented: true
---

# Story: US-288 Account sync reads upcoming car rentals

## User Story

**As a** BookSaver user with a car rental
**I want** my car rental found automatically when my bookings sync
**So that** I never have to register it

## Acceptance Criteria

- [x] **Given** a trip with a confirmed car card, **When** synced, **Then** the Apollo `CarReservation` gives dates with offset, status, total, currency, supplier, class, model and coordinates.
- [x] **Given** that card, **When** synced, **Then** its reservation page is opened in the same tab and gives booking number, depot and desk type, transmission, inclusions, payment timing and price breakdown.
- [x] **Given** the refund lines, **When** Jev answers twice (0.8) and code parses the deadline, **Then** it is stored; otherwise the rental is archived with a reason.
- [x] **Given** a rental past its deadline, cancelled, or missing a fact, **When** synced, **Then** it is not monitored.
- [x] **Given** a complete sync where a stored rental is absent, **When** reconciled, **Then** it is marked absent like a hotel.
- [x] **Given** the reservation page text, **When** sent to Jev or logged, **Then** driver name, e-mail, phone, address and flight number are not included.
- [x] **Given** user 4 on staging, **When** synced, **Then** the Malpensa rental is stored at EUR 281.95.

## Technical Notes

Apollo parsing like the probe (deref `__ref`); `inventory_page_kind` accepts `/my-booking/<digits>`; readiness waits for "Your car rental booking".

## Dependencies

### Requires
- Earlier stories in this intent (see bolt order)

### Enables
- Later stories in this intent

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Two car cards in one trip | Both read |
| Total shown approx. in another currency | Booked currency from the Apollo price |

## Out of Scope

- Registering cars by hand.
