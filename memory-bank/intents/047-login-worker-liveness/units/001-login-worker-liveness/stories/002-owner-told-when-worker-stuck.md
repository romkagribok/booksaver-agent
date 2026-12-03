---
id: 002-owner-told-when-worker-stuck
unit: 001-login-worker-liveness
intent: 047-login-worker-liveness
status: in-progress
priority: must
created: "2026-12-03T00:46:09Z"
assigned_bolt: 127-login-worker-liveness
implemented: false
---

# Story: US-298 The owner is told when the login worker did not recycle

## User Story

**As** the owner
**I want** a Telegram message when the login worker did not come back after a login attempt
**So that** a frozen worker (for example stopped by code in the browser) does not leave logins failing unnoticed

## Acceptance Criteria

- [ ] **Given** an attempt that ended, **When** the worker answers with a new identifier (idle or already serving the next login) within 90 seconds, **Then** nothing is sent.
- [ ] **Given** an attempt that ended, **When** the worker never answers, or answers with the identifier from before the attempt, **Then** the daemon logs a warning and the owner gets one Telegram message with how to restart the container.
- [ ] **Given** a second stuck attempt within 30 minutes, **When** it is detected, **Then** no second message is sent.
- [ ] **Given** any attempt, **When** its result is reported to the user, **Then** the check has not delayed it.
- [ ] **Given** a real worker container paused during an attempt on the home server, **When** the attempt ends, **Then** the alert callback fires.

## Technical Notes

- The runner reads the identifier before starting the attempt and, after `end()`, starts a daemon
  thread that calls `confirm_recycled()` and then the `on_worker_stuck` callback if needed.
- The runtime's callback uses the existing `TelegramBotClient` and `telegram_bot.owner_chat_id`.

## Dependencies

### Requires
- US-297

### Enables
- None
