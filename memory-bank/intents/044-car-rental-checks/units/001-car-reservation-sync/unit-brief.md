---
unit: 001-car-reservation-sync
intent: 044-car-rental-checks
phase: inception
status: stories-defined
unit_type: backend
default_bolt_type: simple-construction-bolt
created: "2026-12-02T02:47:58Z"
updated: "2026-12-02T02:47:58Z"
---

# Unit Brief: Car reservation sync

## Purpose and scope

Find upcoming car rentals during the existing account sync, store them in `bookings` as `product_type='car'`, list them, and load car pages signed in.

## Assigned requirements

FR-1 to FR-4; FR-10 for `/bookings` and the CLI list. See ../../requirements.md.

## Key entities and operations

CarReservationFacts (Apollo + reservation page), car columns on `bookings`/`account_reservations`, car eligibility, session bootstrap cookie filter.

## Technical constraints

Schema rebuild in the v7 style (FK off, copy, rename); hotel rows and constraints unchanged; checks stay hotel-only until unit 2.

## Success criteria

User 4's Malpensa rental appears in `/bookings` with its facts and refund deadline; hotel sync unchanged on staging.

## Story Summary

- **Total Stories**: 4
- **Must Have**: 4

| Story | Title | Bolt |
|---|---|---|
| US-286 | Car pages load signed in | 122-car-reservation-sync |
| US-287 | A car rental is stored as a booking | 122-car-reservation-sync |
| US-288 | Account sync reads upcoming car rentals | 122-car-reservation-sync |
| US-289 | `/bookings` and the CLI list show cars | 122-car-reservation-sync |
