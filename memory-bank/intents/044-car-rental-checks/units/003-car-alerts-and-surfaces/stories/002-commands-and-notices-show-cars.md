---
id: 002-commands-and-notices-show-cars
unit: 003-car-alerts-and-surfaces
intent: 044-car-rental-checks
status: complete
priority: must
created: "2026-12-02T02:47:58Z"
assigned_bolt: 124-car-alerts-and-surfaces
implemented: true
---

# Story: US-294 Checks, savings, `/checknow` and notices name the car

## User Story

**As a** BookSaver user
**I want** my car's checks and savings shown clearly
**So that** I know what was checked

## Acceptance Criteria

- [x] **Given** car checks, **When** `/checks` and its picker run, **Then** they name the car.
- [x] **Given** a car saving, **When** `/savings` runs, **Then** it names the car.
- [x] **Given** `/checknow`, **When** a car is checked, **Then** the completion text names the car.
- [x] **Given** a stalled car, **When** a stall notice is sent, **Then** it names the car.
- [x] **Given** the CLI `checks list`, **When** run, **Then** cars print.

## Technical Notes

One label helper per booking shared by all surfaces.

## Dependencies

### Requires
- Earlier stories in this intent (see bolt order)

### Enables
- Later stories in this intent

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Mixed hotels and cars | Each in its own words |

## Out of Scope

- New commands.
