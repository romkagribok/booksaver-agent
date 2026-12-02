---
unit: 003-car-alerts-and-surfaces
intent: 044-car-rental-checks
phase: inception
status: stories-defined
unit_type: backend
default_bolt_type: simple-construction-bolt
created: "2026-12-02T02:47:58Z"
updated: "2026-12-02T02:47:58Z"
---

# Unit Brief: Car alerts and surfaces

## Purpose and scope

Tell the user about a car saving and show car checks in every command and notice.

## Assigned requirements

FR-9; FR-10 for checks, savings, `/checknow` and notices. See ../../requirements.md.

## Key entities and operations

Car alert renderer, car labels in command replies and stall notices.

## Technical constraints

No URL in alerts; re-alert behaviour unchanged.

## Success criteria

A car alert and every surface render user 4's rental in car words.

## Story Summary

- **Total Stories**: 2
- **Must Have**: 2

| Story | Title | Bolt |
|---|---|---|
| US-293 | Car savings alert tells the user to review it in Booking.com | 124-car-alerts-and-surfaces |
| US-294 | Checks, savings, `/checknow` and notices name the car | 124-car-alerts-and-surfaces |
