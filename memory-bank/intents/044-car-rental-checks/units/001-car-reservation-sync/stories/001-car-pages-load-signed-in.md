---
id: 001-car-pages-load-signed-in
unit: 001-car-reservation-sync
intent: 044-car-rental-checks
status: complete
priority: must
created: "2026-12-02T02:47:58Z"
assigned_bolt: 122-car-reservation-sync
implemented: true
---

# Story: US-286 Car pages load signed in

## User Story

**As a** BookSaver user with a car rental
**I want** BookSaver to open Booking's car pages with my signed-in session
**So that** my reservation is read and my signed-in discounts are used

## Acceptance Criteria

- [x] **Given** a saved session with an `aws-waf-token` cookie, **When** the browser starts, **Then** that cookie is not replayed and the other cookies are.
- [x] **Given** user 4's session on staging, **When** the reservation page, a search and a deal page are opened, **Then** none is "Human Verification" and no "Sign in" control is shown.
- [x] **Given** a "Human Verification" page, **When** it appears, **Then** nothing is clicked and the run ends as a provider failure.
- [x] **Given** the same change, **When** staging runs hotel sync and a hotel check, **Then** both pass as before.
- [x] **Given** the guard, **When** the WAF SDK host is needed (tested with and without), **Then** only `*.edge.sdk.awswaf.com` is added; CAPTCHA hosts stay blocked.

## Technical Notes

Filter in the session bootstrap (`CodeOwnedSessionBootstrap`), not per page. Record the with/without SDK result in the bolt.

## Dependencies

### Requires
- None

### Enables
- Later stories in this intent

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Session without the token cookie | Unchanged |
| Challenge fails anyway | Provider failure; no retry loop |

## Out of Scope

- Solving or bypassing any CAPTCHA; fingerprint changes beyond the current profile.
