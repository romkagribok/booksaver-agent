---
id: 001-rehearsal-on-a-copy
unit: 004-cutover
intent: 042-home-server-migration
status: draft
priority: must
created: "2026-11-29T20:17:07Z"
assigned_bolt: 119-cutover
implemented: false
---

# Story: US-278 BookSaver is rehearsed at home on a copy of production

## User Story

**As** the owner
**I want** BookSaver proven at home on real data before production moves
**So that** I know what breaks, and which users must log in again, before anyone is affected

## Acceptance Criteria

- [ ] **Given** the rehearsal, **When** it runs, **Then** the Telegram poller and all notifications are off at home and the VPS remains the only poller.
- [ ] **Given** each user with an active booking, **When** a check runs at home, **Then** it ends in a verified price or a recorded reason.
- [ ] **Given** the rehearsal has finished, **When** session status is read, **Then** every user's status is recorded and users who must log in again are listed.
- [ ] **Given** the rollback steps, **When** they are run on a copy, **Then** a home backup restores and starts on the VPS image.

## Technical Notes

Follow the VPS snapshot-staging shape: `sqlite3.backup` in the production container, copy it out together with `/data/booking_sessions/` and the same `BOOKSAVER_SECRET_KEY`, run at home on the copy. Without the session files every user reads as missing and the rehearsal measures nothing about session continuity. A check at home may refresh a session that the VPS copy then lacks, so the rehearsal is short and its effect on sessions is what it measures.

## Dependencies

### Requires
- US-274, US-275, US-276, US-277

### Enables
- US-279

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| A session is signed out by the rehearsal | Recorded; the user logs in again on the VPS before cutover or at home after it |
| The home address meets a bot wall | The rehearsal stops; cutover does not proceed until the owner decides |

## Out of Scope

- Running both daemons against live users.
