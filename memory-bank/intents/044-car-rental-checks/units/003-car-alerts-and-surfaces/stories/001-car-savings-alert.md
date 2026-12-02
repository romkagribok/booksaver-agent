---
id: 001-car-savings-alert
unit: 003-car-alerts-and-surfaces
intent: 044-car-rental-checks
status: complete
priority: must
created: "2026-12-02T02:47:58Z"
assigned_bolt: 124-car-alerts-and-surfaces
implemented: true
---

# Story: US-293 Car savings alert tells the user to review it in Booking.com

## User Story

**As a** BookSaver user with a car rental
**I want** a clear alert when the same rental is cheaper
**So that** I can rebook it myself in Booking.com

## Acceptance Criteria

- [x] **Given** a car saving, **When** alerted, **Then** the message names supplier, booked and offered class and model (and if better), depot, dates and times, paid, live total, saving and "Checked as: signed in".
- [x] **Given** a booked-currency total marked approximate, **When** alerted, **Then** the alert names the currency Booking would charge.
- [x] **Given** any car alert, **When** rendered, **Then** it ends "Review and make any changes directly in Booking.com", has no URL and no hotel words.

## Technical Notes

Branch in `render_alert` by `product_type`.

## Dependencies

### Requires
- Earlier stories in this intent (see bolt order)

### Enables
- Later stories in this intent

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Same saving next check | Alerted again, as hotels |

## Out of Scope

- A deal link or guided rebooking.
