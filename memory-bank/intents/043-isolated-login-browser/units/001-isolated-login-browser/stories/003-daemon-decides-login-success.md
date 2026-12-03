---
id: 003-daemon-decides-login-success
unit: 001-isolated-login-browser
intent: 043-isolated-login-browser
status: complete
priority: must
created: "2026-12-02T02:44:31Z"
assigned_bolt: 121-isolated-login-browser
implemented: true
---

# Story: US-285 Only the daemon's own browser decides that a login worked

## User Story

**As** the owner
**I want** the check that a login succeeded to run in the daemon, not in the login container
**So that** a compromised login browser cannot make BookSaver save cookies Booking.com did not accept

## Acceptance Criteria

- [x] **Given** an attempt, **When** it starts, **Then** the signed-out baseline (ADR-035) runs in a headless Chromium launched in the daemon, and that browser is closed when the attempt ends.
- [x] **Given** cookies read from the remote browser, **When** the daemon's probe reads them as signed out, **Then** nothing is saved and the attempt keeps waiting.
- [x] **Given** the remote side returns cookies for other domains, **When** the snapshot is built, **Then** they are dropped by the existing filtering and never saved.
- [x] **Given** the daemon's probe answers `AUTHENTICATED` and the receipt and finalization checks pass, **When** the attempt finishes, **Then** the session is saved as today.
- [x] **Given** a real login in production, **When** it completes, **Then** the release record shows the session verified and saved.

## Technical Notes

- The verifier factory in `browser_runner.py` already takes a `browser` argument. Pass the
  daemon's local headless browser instead of the login browser. The probe uses the same mobile
  profile as scheduled checks.
- The daemon holds `browser_gate` during an attempt, so no scheduled check runs a browser at the same
  time.

## Dependencies

### Requires
- US-284

### Enables
- None

## Out of Scope

- Changes to the probe itself or to the receipt contract.
