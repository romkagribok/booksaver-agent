---
id: 001-owner-hears-of-stalls
unit: 001-owner-stall-alerts
intent: 046-owner-stall-alerts
status: planned
priority: must
created: "2026-12-03T00:49:24Z"
assigned_bolt: 126-owner-stall-alerts
implemented: false
---

# Story: US-296 The owner hears when another user's monitoring stalls or recovers

## User Story

**As** the owner operating BookSaver for invited users
**I want** a Telegram line when another user's reservation stops being checked, and when it recovers
**So that** I can look into a failure before the user has to tell me

## Acceptance Criteria

- [x] **Given** an invited user's reservation stalls, **When** their stall notice is delivered, **Then** the owner chat gets one line with the user's admin label and the reason.
- [x] **Given** that stall recovers, **When** the user's recovery notice is delivered, **Then** the owner chat gets one recovery line.
- [x] **Given** the owner's own reservation stalls, **When** the notice is delivered, **Then** no extra owner line is sent.
- [x] **Given** no owner chat is configured, **When** a user stall notice is delivered, **Then** nothing else is sent.
- [x] **Given** the owner send raises, **When** the user notice was delivered, **Then** the stall is still recorded and the user is not notified again.
- [x] **Given** any owner line, **Then** it contains no property name, booking or reservation id, or Telegram numeric id.

## Technical Notes

- Owner line is sent after the user send and the record write, so dedup follows the user record.

## Dependencies

### Requires
- None

### Enables
- None

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| User without @username | Label "User #N (no @username)" |
| User send fails | No record and no owner line; both retried next run |

## Out of Scope

- Aggregating or rate-limiting owner lines.
