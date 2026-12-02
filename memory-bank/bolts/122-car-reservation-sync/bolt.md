---
id: 122-car-reservation-sync
unit: 001-car-reservation-sync
intent: 044-car-rental-checks
type: simple-construction-bolt
status: complete
stories:
  - 001-car-pages-load-signed-in
  - 002-car-rental-is-a-booking
  - 003-sync-reads-car-rentals
  - 004-bookings-list-shows-cars
created: "2026-12-02T02:47:58Z"
started: "2026-12-02T03:25:00Z"
completed: "2026-12-02T18:05:57Z"
current_stage: null
stages_completed:
  - name: plan
    completed: "2026-12-02T03:25:00Z"
    artifact: implementation-plan.md
  - name: implement
    completed: "2026-12-02T03:51:45Z"
    artifact: implementation-walkthrough.md
  - name: test
    completed: "2026-12-02T04:17:01Z"
    artifact: test-walkthrough.md
requires_bolts: []
enables_bolts:
  - 123-car-price-check
requires_units: []
blocks: false
complexity:
  avg_complexity: 2
  avg_uncertainty: 2
  max_dependencies: 3
  testing_scope: 2
---

# Bolt: 122-car-reservation-sync

## Overview

Find upcoming car rentals during the existing account sync, store them in `bookings` as `product_type='car'`, list them, and load car pages signed in.

## Objective

User 4's Malpensa rental appears in `/bookings` with its facts and refund deadline; hotel sync unchanged on staging.
Human stage checkpoints are skipped under the owner's standing waiver (CLAUDE.local.md point 4).

## Stories Included

- [ ] US-286: Car pages load signed in (001-car-pages-load-signed-in; Must)
- [ ] US-287: A car rental is stored as a booking (002-car-rental-is-a-booking; Must)
- [ ] US-288: Account sync reads upcoming car rentals (003-sync-reads-car-rentals; Must)
- [ ] US-289: `/bookings` and the CLI list show cars (004-bookings-list-shows-cars; Must)

## Bolt Type

**Type**: simple-construction-bolt
**Definition**: `.specsmd/aidlc/templates/construction/bolt-types/simple-construction-bolt.md`

## Stages

- [x] **1. Plan**: Complete → implementation-plan.md
- [x] **2. Implement**: Complete → implementation-walkthrough.md
- [x] **3. Test**: Complete → test-walkthrough.md

## Dependencies

- Requires bolts: none
- Enables: 123-car-price-check
