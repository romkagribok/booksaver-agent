---
unit: 001-owner-stall-alerts
intent: 046-owner-stall-alerts
phase: inception
status: in-progress
unit_type: backend
default_bolt_type: simple-construction-bolt
created: "2026-12-03T00:49:24Z"
updated: "2026-12-03T00:49:24Z"
---

# Unit Brief: Owner stall alerts

## Purpose

Tell the owner, without another user's booking details, when that user's monitoring stalls or recovers.

## Scope

### In Scope
- Owner message builders in `src/booksaver/domain/monitoring_stall.py`.
- A best-effort owner send in `CheckCoordinator._report_monitoring_stalls`.
- The admin user label made shareable (`user_label` in `admin_commands.py`).

### Out of Scope
- Schema changes, aggregation, retries of the owner line.

## Assigned Requirements

| FR | Requirement | Priority |
|----|-------------|----------|
| FR-1 | Owner stall notice | Must |
| FR-2 | Owner recovery notice | Must |

## Domain Concepts

- **Stall notice**: the existing per-reservation user notice recorded in `monitoring_stall_notices`.

## Story Summary

| Metric | Count |
|--------|-------|
| Total Stories | 1 |
| Must Have | 1 |

### Stories

| Story ID | Title | Priority | Status |
|----------|-------|----------|--------|
| US-296 | The owner hears when another user's monitoring stalls or recovers | Must | Planned |

## Dependencies

### Depends On
- None (builds on schema v22 stall notices)

### Depended By
- None

## Technical Context

- Tests: `tests/unit/test_monitoring_stall.py`, `tests/unit/daemon/test_check_coordinator.py`.

## Constraints

- Owner send failure never affects the user notice or its record.

## Success Criteria

### Functional
- [ ] Owner line on each non-owner stall and recovery notice
- [ ] No owner line for the owner's own reservations

### Non-Functional
- [ ] No property or booking detail in the owner line

### Quality
- [ ] Full suite, ruff and mypy pass

## Bolt Suggestions

| Bolt | Type | Stories | Objective |
|------|------|---------|-----------|
| 126-owner-stall-alerts | simple-construction-bolt | US-296 | Owner lines |
