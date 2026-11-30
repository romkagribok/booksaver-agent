---
id: 001-runs-natively-on-arm64
unit: 002-booksaver-on-home-server
intent: 042-home-server-migration
status: complete
priority: must
created: "2026-11-29T20:17:07Z"
assigned_bolt: 117-booksaver-on-home-server
implemented: true
---

# Story: US-274 BookSaver runs natively on ARM64

## User Story

**As** the owner
**I want** the BookSaver image built and qualified for the home server's processor
**So that** checks run at full speed without emulation

## Acceptance Criteria

- [x] **Given** the image built on the host, **When** it is inspected, **Then** its architecture is `arm64`.
- [x] **Given** that image, **When** the test suite runs inside it, **Then** it passes.
- [ ] **Given** a copy of production data with the poller and notifications off, **When** a signed-in mobile-web check of one of the owner's bookings runs from the home address, **Then** it verifies a price.
  - 2026-11-30: not met as written; accepted by the owner when closing the move. The check ran signed in from the home address and reached production's verdict for the same booking, but that verdict is "no availability": the owner's only active booking is sold out. Left open for a booking with availability or the rehearsal (US-278).
- [x] **Given** the issue #1 probe, **When** it runs from the home server, **Then** its result (page reached or challenged) is recorded; a challenge is never solved.

## Technical Notes

The Dockerfile has no architecture pin; `python:3.12-slim` and Playwright's Chromium both ship ARM64 builds. A full build replaces the VPS's layered `QUALIFIED_BASE` procedure for the first home image.

## Dependencies

### Requires
- US-273

### Enables
- US-275, US-278

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| A dependency has no ARM64 wheel | Built from source in the image, or the gap is recorded and the story stops |
| The home address is challenged by Booking.com | The check fails closed; recorded as a finding for FR-9 |

## Out of Scope

- Any change to check behaviour.
