---
id: 002-daemon-drives-remote-login-browser
unit: 001-isolated-login-browser
intent: 043-isolated-login-browser
status: complete
priority: must
created: "2026-12-02T02:44:31Z"
assigned_bolt: 121-isolated-login-browser
implemented: true
---

# Story: US-284 The daemon drives the remote login browser and pulls only cookies

## User Story

**As** a user logging in through `/connect`
**I want** the login to look and work exactly as before
**So that** the move to a separate container costs me nothing

## Acceptance Criteria

- [x] **Given** `browser_worker_url` is set, **When** a user opens their `/connect` link, **Then** the daemon starts the attempt on the worker, connects over Playwright's remote protocol, and the Booking.com sign-in page appears in the viewer.
- [x] **Given** the remote browser, **When** the login window is prepared, **Then** Booking.com-only navigation, cancelled downloads, kiosk and full-screen window, and the mobile and desktop profiles behave as today (existing tests pass against the remote runner).
- [x] **Given** the viewer, **When** it connects to `/websockify`, **Then** Caddy still routes to `booksaver:6080`, the daemon passes the bytes to the worker's websockify unread, and a wrong token is refused by websockify.
- [x] **Given** a worker that cannot be reached, refuses the start, or drops the connection, **When** an attempt runs, **Then** it fails with the existing setup or browser failure message and no Chromium is launched in the daemon's container.
- [x] **Given** any end of an attempt, **When** the runner finishes, **Then** it closes the remote connection and asks the worker to end the attempt.
- [x] **Given** the owner on an iPhone in Telegram, **When** they log in using paste and switch to another app and back within three minutes, **Then** the login completes.

## Technical Notes

- `SystemRemoteBrowserRunner` keeps its loop; only the place the browser comes from changes. Do not pass
  `env` to the remote launch (today it passes `dict(os.environ)`).
- Without `browser_worker_url` the in-process path stays for development and tests.
- Passthrough: a standard-library TCP relay on port 6080 to `booksaver-login:6080`; no parsing.
- If Playwright's remote protocol lacks something the runner uses, the bolt plan picks
  `connect_over_cdp` with the worker launching Chromium itself.

## Dependencies

### Requires
- US-283

### Enables
- US-285

## Out of Scope

- Viewer, paste and resume changes.
