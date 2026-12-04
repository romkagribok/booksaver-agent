---
id: 003-checks-and-alert
unit: 001-legible-reports
intent: 040-legible-reports
status: complete
priority: must
created: "2026-11-11T00:10:37Z"
assigned_bolt: 113-legible-reports
implemented: true
---

# Story: US-267 /checks, /checknow and the alert speak plainly

## User Story

**As a** BookSaver user
**I want** check results and alerts in plain words
**So that** I know what happened without reading codes

## Acceptance Criteria

- [x] **Given** checks of a booking, **When** I open /checks, **Then** the reply names the hotel, stay and price paid, and each line reads "<d Mon>, <HH:MM> UTC: <price>, <difference> below/above what you paid" or a plain reason. Evidence: staged `/checks` replay free of IDs and codes; unit tests for stay, time and price formats. Staging only.
- [x] **Given** a check-now result with a saving under 5, **When** it completes, **Then** the reply says it is under the 5 <currency> alert minimum. Evidence: `test_success_under_the_alert_minimum_says_so`.
- [x] **Given** any failure code, **When** shown, **Then** a plain sentence appears, never the code. Evidence: `test_every_failure_reads_without_its_code`.
- [x] **Given** an alert, **When** sent, **Then** it shows "Checked as: signed in to your Booking.com account" (with "Genius prices were shown" when present), not the browser profile. Evidence: `tests/unit/savings/test_pipeline.py` asserts "Checked as   : signed in to your Booking.com account".

## Dependencies

### Requires
- None

### Enables
- None

## Out of Scope

- Admin, incident and sign-in replies.
