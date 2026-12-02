---
intent: 044-car-rental-checks
phase: inception
status: units-decomposed
created: "2026-12-02T02:47:58Z"
updated: "2026-12-02T02:47:58Z"
---

# Unit Decomposition

## Units Overview

### Unit 1: 001-car-reservation-sync

- **Bolt:** `122-car-reservation-sync`
- **Requirements:** FR-1 to FR-4, plus FR-10 (`/bookings` and CLI list)
- **Stories:** US-286, US-287, US-288, US-289
- **Delivers:** car rentals are found, stored and listed, and car pages load signed in.

### Unit 2: 002-car-price-check

- **Bolt:** `123-car-price-check`
- **Requirements:** FR-5 to FR-8
- **Stories:** US-290, US-291, US-292
- **Delivers:** a signed-in search, proven deal totals and the car equivalence rules.

### Unit 3: 003-car-alerts-and-surfaces

- **Bolt:** `124-car-alerts-and-surfaces`
- **Requirements:** FR-9, plus FR-10 for checks, savings, `/checknow` and notices
- **Stories:** US-293, US-294
- **Delivers:** car alerts and car-aware command replies.

## Requirement-to-Unit Mapping

| FR | Unit |
|----|------|
| FR-1, FR-2, FR-3, FR-4 | 001-car-reservation-sync |
| FR-5, FR-6, FR-7, FR-8 | 002-car-price-check |
| FR-9 | 003-car-alerts-and-surfaces |
| FR-10 | 001 (`/bookings`, CLI list) and 003 (the rest) |
| FR-11 | Released with unit 3; no flag |

## Unit Dependency Graph

```text
001-car-reservation-sync -> 002-car-price-check -> 003-car-alerts-and-surfaces
```

## Execution Order

1. **Unit 1** can ship on its own. Cars are stored and listed, but no car check runs yet, because
   checks are filtered to hotels until unit 2.
2. **Units 2 and 3** ship together, so that no car saving can be detected before it can be
   alerted correctly.
