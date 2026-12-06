---
id: 002-repository-hygiene
unit: 002-retire-jev-comparison
intent: 048-maintenance-closeout
status: complete
priority: should
created: "2026-12-03T23:41:53Z"
assigned_bolt: 129-retire-jev-comparison
implemented: true
---

# Story: US-303 The repository is tidy and watched for vulnerable dependencies

## User Story

**As** the owner
**I want** the one-off probe, stale worktrees, merged branches and old images gone, and Dependabot watching dependencies
**So that** maintenance mode starts from a clean state and I hear about security fixes

## Acceptance Criteria

- [x] **Given** `scripts/inventory_refresh_probe.py`, **When** the release is done, **Then** it is removed and `price_check_probe.py` still works.
- [x] **Given** the test suite, **When** run, **Then** no fixture triggers the `schedule.check_interval` deprecation warning.
- [x] **Given** the GitHub repository, **When** checked, **Then** Dependabot alerts and security updates are on and merged branches delete automatically.
- [x] **Given** worktrees, branches and home-server images, **When** cleaned, **Then** only live worktrees, unmerged branches, `latest` and one rollback image remain.

## Dependencies

### Requires
- None

### Enables
- None
