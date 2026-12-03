---
unit: 002-retire-jev-comparison
intent: 048-maintenance-closeout
phase: inception
status: stories-defined
unit_type: backend
default_bolt_type: simple-construction-bolt
created: "2026-12-03T23:41:53Z"
updated: "2026-12-03T23:41:53Z"
---

# Unit Brief: Retire the Jev comparison

## Purpose

Remove the retired comparison experiment and do the repository hygiene that ships with that release.

## Scope

### In Scope
- Comparison domain and persistence modules, `[jev_comparison]` config, CLI wiring, tests.
- Schema v28 migration dropping the two comparison tables.
- Removing `scripts/inventory_refresh_probe.py`; test fixtures off `schedule.check_interval`.
- Dependabot alerts and security updates, branch auto-delete, stale worktrees and branches, home-server image prune.

### Out of Scope
- The non-goals in `requirements.md`.

## Assigned Requirements

| FR | Requirement | Priority |
|----|-------------|----------|
| FR-4 | Remove the retired Jev price comparison | Must |
| FR-5 | Repository hygiene | Should |
