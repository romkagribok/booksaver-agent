---
id: 003-car-equivalence-rules
unit: 002-car-price-check
intent: 044-car-rental-checks
status: complete
priority: must
created: "2026-12-02T02:47:58Z"
assigned_bolt: 123-car-price-check
implemented: true
---

# Story: US-292 Car equivalence rules decide a saving

## User Story

**As a** BookSaver user
**I want** a saving reported only for the same rental
**So that** I can rebook without losing anything

## Acceptance Criteria

- [x] **Given** a proven offer, **When** any of supplier, depot, desk type, dates and times, transmission, class (same or better), mileage, booked inclusions, free cancellation, payment timing or currency differs, **Then** it is rejected with that reason.
- [x] **Given** several equivalent offers, **When** selected, **Then** the cheapest wins.
- [x] **Given** a saving under 5, **When** decided, **Then** no alert (intent 039).
- [x] **Given** hotel checks, **When** decided, **Then** hotel rules are unchanged.

## Technical Notes

Policy keyed by `product_type` (US-016's sketch); one unit test per rule.

## Dependencies

### Requires
- Earlier stories in this intent (see bolt order)

### Enables
- Later stories in this intent

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Better class, same price | Not a saving |
| Offer includes more | Allowed |

## Out of Scope

- Relaxing to other suppliers.
