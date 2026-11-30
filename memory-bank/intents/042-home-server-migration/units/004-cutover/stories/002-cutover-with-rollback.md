---
id: 002-cutover-with-rollback
unit: 004-cutover
intent: 042-home-server-migration
status: complete
priority: must
created: "2026-11-29T20:17:07Z"
assigned_bolt: 119-cutover
implemented: true
---

# Story: US-279 Production moves home with the VPS held as rollback

## User Story

**As** the owner
**I want** production moved to the home server in one planned step with a tested way back
**So that** users keep their bookings, history and alerts through the move

## Acceptance Criteria

- [x] **Given** the cutover, **When** the release record is read, **Then** the VPS container was stopped before the home container started.
- [x] **Given** the home server is live, **When** production is read back, **Then** a scheduled slot completed, a message was delivered and a `/connect` login succeeded.
- [x] **Given** the row counts before and after, **When** they are compared, **Then** users, bookings and check history match the VPS at the stop, and each user's session status after their first check at home is recorded against their status on the VPS before the stop.
- [ ] **Given** 14 days have passed, **When** the release record is closed, **Then** it holds the owner's decision on the VPS and the VPS runbook is marked superseded.
  - Decision recorded 2026-11-30 (cancel after the window) and the VPS runbook marked superseded; the cancellation date is added to the release record when it happens.

## Technical Notes

Goes through the operations agent with a release record. The `ssh booksaver` alias moves to the home server only after the rollback window. Users who must log in again (from US-278) are told before the cutover.

## Dependencies

### Requires
- US-278

### Enables
- Car-rental work from a home address (separate intent)

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Cutover fails before the home daemon is healthy | Start the VPS daemon again; nothing was changed there |
| A fault appears days later | Roll back with the newest home backup; the release record says what was lost |

## Out of Scope

- Decommissioning the VPS before the owner decides.
