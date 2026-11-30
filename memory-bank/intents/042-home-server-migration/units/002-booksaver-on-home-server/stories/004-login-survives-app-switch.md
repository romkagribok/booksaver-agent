---
id: 004-login-survives-app-switch
unit: 002-booksaver-on-home-server
intent: 042-home-server-migration
status: complete
priority: must
created: "2026-11-30T02:33:26Z"
assigned_bolt: 117-booksaver-on-home-server
implemented: true
---

# Story: US-281 The login page reconnects after the user switches apps

## User Story

**As** a user logging in through `/connect` on a phone
**I want** the remote browser to come back when I return from my mail app with a verification code
**So that** I can finish the login instead of starting over

## Background

Found by the owner on 2026-11-30 during the cutover read-back (US-275), from an iPhone in
Telegram: switching to Outlook to copy the code and returning showed "The remote browser
connection was lost. Return to Telegram and try /connect again." The viewer reconnects only when
noVNC reports a disconnect as not clean. noVNC 1.6.0, which the image installs, reports a socket
closed while connected as clean (`_socketClose`, case `connected`), so a drop after an app switch
went straight to the final message and blocked the reconnect that returning to the page should
start. The server side (ADR-053: three-minute grace, resume on return) was not involved.

## Acceptance Criteria

- [x] **Given** a connected viewer whose socket drops, **When** the drop is reported clean, **Then** the viewer reconnects once, as it already did for an unclean drop.
- [x] **Given** a flapping connection, **When** a second drop follows within five seconds of the reconnect, **Then** the viewer stops and shows the final message, as today.
- [x] **Given** the owner on a phone, **When** they switch to their mail app during a login and return within three minutes, **Then** the remote browser is back and the login can be finished.

## Technical Notes

`infrastructure/remote_auth/viewer.py`, the `disconnect` handler: drop the `clean===false`
condition. Every disconnect that reaches the handler is unrequested, because the viewer's own
closes set `rfb` to null first and return early.

## Dependencies

### Requires
- US-275

### Enables
- US-279

## Out of Scope

- A socket that never reports closing after an app switch. If the phone test shows one, it gets its own story.
