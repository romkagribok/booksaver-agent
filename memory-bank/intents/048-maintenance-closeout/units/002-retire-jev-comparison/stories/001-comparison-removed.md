---
id: 001-comparison-removed
unit: 002-retire-jev-comparison
intent: 048-maintenance-closeout
status: planned
priority: must
created: "2026-12-03T23:41:53Z"
assigned_bolt: 129-retire-jev-comparison
implemented: false
---

# Story: US-302 The retired Jev comparison is removed from code, config and database

## User Story

**As** the owner
**I want** the comparison experiment's code, config section and tables removed
**So that** there is less code to keep working in maintenance mode

## Acceptance Criteria

- [ ] **Given** the source tree, **When** searched, **Then** nothing that only the paired experiment used remains, and the live Jev caps in `[jev_comparison]` still apply.
- [ ] **Given** a version 27 database with comparison rows, **When** migrated, **Then** the two tables are gone and other tables are unchanged.
- [ ] **Given** a config that still sets `enabled` or `participants`, **When** loaded, **Then** it loads and those keys are ignored.
- [ ] **Given** the new image on the home server, **When** started, **Then** the migration runs, the health check passes and a price check still works.

## Dependencies

### Requires
- None

### Enables
- None
