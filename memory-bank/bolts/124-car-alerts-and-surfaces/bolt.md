---
id: 124-car-alerts-and-surfaces
unit: 003-car-alerts-and-surfaces
intent: 044-car-rental-checks
type: simple-construction-bolt
status: complete
stories:
  - 001-car-savings-alert
  - 002-commands-and-notices-show-cars
created: "2026-12-02T02:47:58Z"
started: "2026-12-02T05:23:05Z"
completed: "2026-12-02T18:05:57Z"
current_stage: null
stages_completed:
  - name: plan
    completed: "2026-12-02T05:23:05Z"
    artifact: implementation-plan.md
  - name: implement
    completed: "2026-12-02T05:34:00Z"
    artifact: implementation-walkthrough.md
  - name: test
    completed: "2026-12-02T05:34:00Z"
    artifact: test-walkthrough.md
requires_bolts:
  - 123-car-price-check
enables_bolts: []
requires_units:
  - 002-car-price-check
blocks: false
complexity:
  avg_complexity: 1
  avg_uncertainty: 1
  max_dependencies: 1
  testing_scope: 1
---

# Bolt: 124-car-alerts-and-surfaces

## Overview

Tell the user about a car saving and show car checks in every command and notice.

## Objective

A car alert and every surface render user 4's rental in car words.
Human stage checkpoints are skipped under the owner's standing waiver (CLAUDE.local.md point 4).

## Stories Included

- [ ] US-293: Car savings alert tells the user to review it in Booking.com (001-car-savings-alert; Must)
- [ ] US-294: Checks, savings, `/checknow` and notices name the car (002-commands-and-notices-show-cars; Must)

## Bolt Type

**Type**: simple-construction-bolt
**Definition**: `.specsmd/aidlc/templates/construction/bolt-types/simple-construction-bolt.md`

## Stages

- [x] **1. Plan**: Complete → implementation-plan.md
- [x] **2. Implement**: Complete → implementation-walkthrough.md
- [x] **3. Test**: Complete → test-walkthrough.md

## Dependencies

- Requires bolts: 123-car-price-check
- Enables: none
