---
id: 002-login-page-through-funnel
unit: 002-booksaver-on-home-server
intent: 042-home-server-migration
status: draft
priority: must
created: "2026-11-29T20:17:07Z"
assigned_bolt: 117-booksaver-on-home-server
implemented: false
---

# Story: US-275 Users reach the login page through Funnel and Caddy

## User Story

**As** a BookSaver user
**I want** to open my login link and sign in to Booking.com on my phone as before
**So that** the move changes nothing for me except the address

## Acceptance Criteria

- [ ] **Given** a phone on mobile data, **When** the owner opens a `/connect` link and signs in through the streamed browser, **Then** the login completes.
- [ ] **Given** Funnel is on, **When** the home public address is scanned from outside, **Then** no TCP port is open.
- [ ] **Given** the Caddy configuration, **When** it is read, **Then** it has no access log and `/websockify` goes to port 6080, everything else to 8080.
- [ ] **Given** the bot sends a login link, **When** it is read, **Then** it carries the new address.

## Technical Notes

TLS ends on the host (tailscaled or Caddy; the plan stage picks one and records why). If Funnel fails from the macOS daemon or drops the WebSocket, stop and take the fallback order in the requirements to the owner.

## Dependencies

### Requires
- US-272, US-274

### Enables
- US-279

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Funnel is switched off | The login page is unreachable from outside; checks and alerts continue |
| A user opens an old link with the VPS address after cutover | It fails; the bot issues a new link on request |

## Out of Scope

- A custom domain; other public services.
