---
intent: 044-car-rental-checks
created: "2026-12-02T02:47:58Z"
completed: "2026-12-02T02:47:58Z"
status: complete
---

# Inception Log: car-rental-checks

## Overview

**Intent:** Booking.com car rentals are found, stored, checked signed in, and alerted like hotels.
**Type:** New feature (GitHub issue #1; supersedes US-016).

## Artifacts Created

| Artifact | Status | File |
|----------|--------|------|
| Requirements | Approved | requirements.md |
| System Context | Complete | system-context.md |
| Units | Complete | units.md |
| Stories | 9 (US-286 to US-294) | units/*/stories/ |
| Bolt Plan | 3 bolts (122 to 124) | memory-bank/bolts/121-123 |

## Spikes

| Date | Where | Result |
|------|-------|--------|
| 2026-11-10 | VPS (deleted) | `cars.booking.com` was CAPTCHA-walled from the VPS IP. The trips-page Apollo `CarReservation` holds the car facts. |
| 2026-12-01 | Home server, throwaway containers, logged out | Plain Playwright gets the CAPTCHA. The production browser-use profile gets results. Phone deal links are same-tab. |
| 2026-12-01 | Home server, production runtime on cloned state, user 4 (three runs, daemon paused about 2.5 min each, restored healthy) | The replayed `aws-waf-token` causes the CAPTCHA; without it everything loads signed in. Signed-in prices are about 16% lower. Coordinate search works. Reservation page facts are known. Probe outputs were deleted on the owner's instruction. |

## Decision Log

| Date | Decision | Rationale | Approved |
|------|----------|-----------|----------|
| 2026-12-01 | Signed-in checks are required | Genius and other user discounts (about 16% seen) | Owner |
| 2026-12-01 | Search by coordinates | Reservation data has coordinates, not airport codes | Owner |
| 2026-12-01 | Same supplier only; engineering's matching rules accepted | Cover and deposits differ across suppliers | Owner |
| 2026-12-01 | One `bookings` table for hotels and cars | "A car is also a booking" | Owner |
| 2026-12-01 | Alert says review in Booking.com, with no link | Owner preference; signed deal URLs may expire | Owner |
| 2026-12-01 | Roll out to all users, no flag | Users are the owner's friends | Owner |
| 2026-12-02 | Currency: search in the booked currency; switch on the page if possible; otherwise no comparison | Owner's rule for all of BookSaver | Owner |
| 2026-12-02 | Do not replay the login-time WAF token; never solve a CAPTCHA | Spike root cause; a fresh silent challenge is Booking's normal flow | Engineering (reported to owner) |
| 2026-12-02 | Simple construction bolts, units shipped 1 then 2 and 3 together | House practice; no car saving before car alerts exist | Engineering |
| 2026-12-02 | Human checkpoints skipped | Standing waiver, CLAUDE.local.md point 4 | Owner standing waiver |

## Scope Changes

| Date | Change | Reason | Impact |
|------|--------|--------|--------|
| 2026-12-02 | Intent 019's "non-hotel products out of scope" is lifted for car rentals | This intent | Trip-card skip becomes car sync |
| 2026-12-02 | US-016 is superseded by this intent | Same goal, concrete product | Story marked superseded |

## Ready for Construction

**Checklist:**
- [x] Requirements approved (owner decisions above)
- [x] Units defined
- [x] Stories created for all units
- [x] Bolts planned
- [x] Human checkpoints skipped under the standing waiver

**Next steps:** construction of bolt 122, then 122 and 123.
