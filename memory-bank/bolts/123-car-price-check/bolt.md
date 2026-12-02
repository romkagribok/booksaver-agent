---
id: 123-car-price-check
unit: 002-car-price-check
intent: 044-car-rental-checks
type: simple-construction-bolt
status: complete
stories:
  - 001-search-opens-at-booked-rental
  - 002-jev-picks-code-proves-deal
  - 003-car-equivalence-rules
created: "2026-12-02T02:47:58Z"
started: "2026-12-02T04:19:49Z"
completed: "2026-12-02T18:05:57Z"
current_stage: null
stages_completed:
  - name: plan
    completed: "2026-12-02T04:19:49Z"
    artifact: implementation-plan.md
  - name: implement
    completed: "2026-12-02T05:21:50Z"
    artifact: implementation-walkthrough.md
  - name: test
    completed: "2026-12-02T05:21:50Z"
    artifact: test-walkthrough.md
requires_bolts:
  - 122-car-reservation-sync
enables_bolts:
  - 124-car-alerts-and-surfaces
requires_units:
  - 001-car-reservation-sync
blocks: false
complexity:
  avg_complexity: 3
  avg_uncertainty: 2
  max_dependencies: 3
  testing_scope: 2
---

# Bolt: 123-car-price-check

## Overview

Run a signed-in car search for each monitored car rental, let Jev pick matching cars, prove each candidate's price on its deal page, and decide a saving with car equivalence rules.

## Objective

User 4's rental is checked three times a day in EUR; a fabricated cheaper equivalent fixture raises a saving and each rule rejects its counter-example.
Human stage checkpoints are skipped under the owner's standing waiver (CLAUDE.local.md point 4).

## Stories Included

- [ ] US-290: The car search opens at the booked rental in the booked currency (001-search-opens-at-booked-rental; Must)
- [ ] US-291: Jev picks matching cars and code proves the deal price (002-jev-picks-code-proves-deal; Must)
- [ ] US-292: Car equivalence rules decide a saving (003-car-equivalence-rules; Must)

## Bolt Type

**Type**: simple-construction-bolt
**Definition**: `.specsmd/aidlc/templates/construction/bolt-types/simple-construction-bolt.md`

## Stages

- [x] **1. Plan**: Complete → implementation-plan.md
- [x] **2. Implement**: Complete → implementation-walkthrough.md
- [x] **3. Test**: Complete → test-walkthrough.md

## Dependencies

- Requires bolts: 122-car-reservation-sync
- Enables: 124-car-alerts-and-surfaces
