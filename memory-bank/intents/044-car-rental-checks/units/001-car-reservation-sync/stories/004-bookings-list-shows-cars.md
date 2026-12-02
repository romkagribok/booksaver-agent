---
id: 004-bookings-list-shows-cars
unit: 001-car-reservation-sync
intent: 044-car-rental-checks
status: complete
priority: must
created: "2026-12-02T02:47:58Z"
assigned_bolt: 122-car-reservation-sync
implemented: true
---

# Story: US-289 `/bookings` and the CLI list show cars

## User Story

**As a** BookSaver user
**I want** my car rentals listed with my hotels
**So that** I can see what is monitored

## Acceptance Criteria

- [x] **Given** a monitored car, **When** `/bookings` runs, **Then** it shows supplier, class and model, depot, pick-up and drop-off times, total and refund deadline.
- [x] **Given** an ineligible car, **When** `/bookings` runs, **Then** it shows the reason in car words.
- [x] **Given** the CLI `bookings list`, **When** run, **Then** cars print without errors.

## Technical Notes

Branch on `product_type` in `_render_inventory` and the CLI.

## Dependencies

### Requires
- Earlier stories in this intent (see bolt order)

### Enables
- Later stories in this intent

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Only cars, no hotels | List renders |

## Out of Scope

- Changing the hotel layout.
