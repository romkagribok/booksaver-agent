---
id: 001-cancellation-ended
unit: 001-legible-reports
intent: 040-legible-reports
status: complete
priority: must
created: "2026-11-11T00:10:37Z"
assigned_bolt: 113-legible-reports
implemented: true
---

# Story: US-265 A passed free-cancellation date is read as ended

## User Story

**As a** BookSaver user
**I want** a booking whose free cancellation has ended to be recorded that way
**So that** its terms are known and reported correctly

## Acceptance Criteria

- [x] **Given** Jev reads "free until a date" and the date has passed, **When** synced, **Then** the reservation is not refundable with the note "Free cancellation ended on <date>." and counts as read. Evidence: offline Jev read of the real Aloft page 3/3 as ended (bolt 113 test report); unit test `test_a_passed_free_cancellation_date_is_read_as_ended`. Evidenced on staging only; production path not observable (stay ended).
- [x] **Given** a future free-cancellation date, **When** synced, **Then** it is refundable with that deadline as before. Evidence: unit tests for refund deadlines (`test_refund_deadline_is_parsed_by_code_with_a_timezone_margin`); unchanged behaviour.
- [x] **Given** a deadline after check-in, **When** synced, **Then** the terms stay unread. Evidence: unit test case `free_until_date` after check-in stays unread.

## Dependencies

### Requires
- None

### Enables
- None

## Out of Scope

- Admin, incident and sign-in replies.
