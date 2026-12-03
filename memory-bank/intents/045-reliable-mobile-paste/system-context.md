---
intent: 045-reliable-mobile-paste
phase: inception
status: draft
created: "2026-12-03T00:24:10Z"
updated: "2026-12-03T00:24:10Z"
---

# Paste reaches the remote login reliably from a phone - System Context

## System Overview

The `/connect` viewer page (`viewer.py`) runs in Telegram's Mini App on the user's phone. It
turns a paste into VNC key events, one per tick, sent over the websocket through the daemon's
passthrough to x11vnc in the `booksaver-login` container (ADR-067). Only the page changes.

## Actors

- **User** (human): pastes a password or verification code into the streamed Booking.com page.

## Context Diagram

```text
phone clipboard -> viewer page (paced key events, 150 ms) --wss--> daemon passthrough
  --> websockify -> x11vnc -> Xvfb -> Chromium (Booking.com field)
```

## External Integrations

- Booking.com sign-in page: its code boxes move focus asynchronously after each character.

## Constraints

- The viewer cannot see when the remote page moves focus; pacing is the only lever on the page.
