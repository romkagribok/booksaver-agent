---
id: 002-jev-picks-code-proves-deal
unit: 002-car-price-check
intent: 044-car-rental-checks
status: complete
priority: must
created: "2026-12-02T02:47:58Z"
assigned_bolt: 123-car-price-check
implemented: true
---

# Story: US-291 Jev picks matching cars and code proves the deal price

## User Story

**As a** BookSaver user
**I want** only real, exact prices compared
**So that** I am not alerted on rounded or partial prices

## Acceptance Criteria

- [x] **Given** the results page, **When** read, **Then** code builds cards with class, model, transmission, seats, mileage, depot, desk type, inclusions, payment timing, free cancellation, supplier and rounded price.
- [x] **Given** a same-supplier card, **When** Jev compares it with the booked car twice (0.8), **Then** it is same, better or neither.
- [x] **Given** a same or better card cheaper than the booked total, **When** proven, **Then** its deal page opens in the same tab and code reads the exact "Total", the free-cancellation line, mileage and inclusions.
- [x] **Given** any page, **When** acting, **Then** "Continue", "Add extras", reserve, pay and cancel controls are never clicked and one tab is kept.
- [x] **Given** Jev spend, **When** recorded, **Then** it goes to the existing ledger under the 0.25 USD cap.

## Technical Notes

Deal links are same-tab anchors on the phone layout; return with Back or by re-opening the search URL.

## Dependencies

### Requires
- Earlier stories in this intent (see bolt order)

### Enables
- Later stories in this intent

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Deal total differs from card | Deal total counts |
| Deal page lacks free cancellation | Not a candidate |

## Out of Scope

- Adding extras or insurance.
