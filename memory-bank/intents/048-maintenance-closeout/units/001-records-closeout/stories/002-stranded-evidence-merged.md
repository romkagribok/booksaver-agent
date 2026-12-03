---
id: 002-stranded-evidence-merged
unit: 001-records-closeout
intent: 048-maintenance-closeout
status: planned
priority: must
created: "2026-12-03T23:41:53Z"
assigned_bolt: 128-records-closeout
implemented: false
---

# Story: US-300 Release evidence left outside main is merged

## User Story

**As** the owner
**I want** release records that exist only in old worktrees or as untracked files committed
**So that** the release history is complete in one place before the worktrees are removed

## Acceptance Criteria

- [ ] **Given** the untracked records 0ca8b8f, 11d10e7, 65633be, dd7d33e, 4b52ea3, 3fa2487 and the unit 023-010 deployment notes, **When** the close-out is done, **Then** they are on `main`.
- [ ] **Given** the repository-streamlining preflight and cleanup report, **When** reconciled, **Then** they are no longer `blocked` and point to the 3fa2487 record.
- [ ] **Given** leftovers `main` already supersedes, **When** reviewed, **Then** the walkthrough lists them as superseded.

## Dependencies

### Requires
- None

### Enables
- None
