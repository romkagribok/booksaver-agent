---
id: 001-search-opens-at-booked-rental
unit: 002-car-price-check
intent: 044-car-rental-checks
status: complete
priority: must
created: "2026-12-02T02:47:58Z"
assigned_bolt: 123-car-price-check
implemented: true
---

# Story: US-290 The car search opens at the booked rental in the booked currency

## User Story

**As a** BookSaver user with a car rental
**I want** the check to search my exact rental, signed in, in my booking's currency
**So that** the price is comparable with what I paid

## Acceptance Criteria

- [x] **Given** a monitored car, **When** checked, **Then** the URL has pick-up and drop-off coordinates and names, local dates and times, driver age, supplier filter and `prefcurrency` = booked currency.
- [x] **Given** the page shows another currency, **When** Booking's currency picker offers the booked one, **Then** the check switches to it.
- [x] **Given** the booked currency cannot be shown, **When** checked, **Then** the result is "currency unavailable" and nothing is compared.
- [x] **Given** a one-way rental, **When** checked, **Then** the drop-off differs from the pick-up.
- [x] **Given** no results or no supplier match, **When** checked, **Then** the result is "no comparable offer".
- [x] **Given** user 4 on staging, **When** checked, **Then** Budget cars at Malpensa for 27 Jan 22:00 to 1 Feb 18:30 are listed.

## Technical Notes

Supplier filter falls back to code filtering of cards when it returns nothing.

## Dependencies

### Requires
- Earlier stories in this intent (see bolt order)

### Enables
- Later stories in this intent

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Supplier name differs in the filter | Code filters cards by supplier text |
| Currency picker click | Allowed label; never "Continue" |

## Out of Scope

- Searching other suppliers.
