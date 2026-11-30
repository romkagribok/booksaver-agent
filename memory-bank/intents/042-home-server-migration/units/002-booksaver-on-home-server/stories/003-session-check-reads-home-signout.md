---
id: 003-session-check-reads-home-signout
unit: 002-booksaver-on-home-server
intent: 042-home-server-migration
status: complete
priority: must
created: "2026-11-30T00:41:15Z"
assigned_bolt: 117-booksaver-on-home-server
implemented: true
---

# Story: US-280 The session check recognises Booking.com's sign-out answer as served at home

## User Story

**As** the owner
**I want** the saved-session check to recognise Booking.com's signed-out answer in the shape the home address receives
**So that** checks and logins work from the home server as they do from the VPS

## Background

Found on 2026-11-30 in bolt 117's rehearsal. Before trusting a saved session, the application
asks `https://secure.booking.com/myaccount.html` without cookies and expects the signed-out
answer; only then does it ask with the session. From the VPS that cookie-less request gets the
edge's pending answer (202, `x-amzn-waf-action: challenge`, CloudFront). From the home address it
gets a plain redirect: 302 to `https://account.booking.com/auth/oauth2?...`, empty body, server
`nginx`, and **no `content-type` header**. Both classifiers accept that redirect only when
`content-type` is `text/html`, so at home the cookie-less control is never recognised, no session
can be verified, and every refresh ends `provider_failure` before a page is read.

## Acceptance Criteria

- [x] **Given** a 302 to `https://account.booking.com/auth/oauth2` with no `content-type` header, **When** the saved-session check classifies it, **Then** the result is signed out.
- [x] **Given** the same response, **When** the login verifier classifies it, **Then** the result is signed out and the recorded media class is `missing`.
- [x] **Given** that redirect with any other `content-type` (for example `application/json`), **When** either classifier reads it, **Then** it is not signed out, as today.
- [x] **Given** a 302 to any other host or path, with or without `content-type`, **When** either classifier reads it, **Then** it is not signed out, as today.
- [x] **Given** the rebuilt image at home and a copy of production data, **When** the owner's saved session is checked, **Then** the refresh gets past session verification.

## Technical Notes

`classify_account_response` in `infrastructure/browser/session_maintenance.py` and
`_classify_response` in `infrastructure/remote_auth/network_session.py`. The redirect target
checks stay exactly as they are; only an absent `content-type` is additionally accepted, because
a redirect with an empty body has no media to describe. The evidence still records the media
class, so the `booking-account-session-v2` contract label is unchanged.

## Dependencies

### Requires
- US-274 (the image and the rehearsal copy that found this)

### Enables
- US-275, US-278

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| 302 to the sign-in address with `content-type: application/json` | Not signed out (contract changed or retry later), as today |
| 302 with no `location` header and no `content-type` | Not signed out, as today |
| 200 with no `content-type` | Not authenticated, as today |

## Out of Scope

- The authenticated (200) answer's rules. If that also differs at home, the rehearsal will show it and it gets its own story.
- Any change to how the VPS's 202 pending answer is handled.
