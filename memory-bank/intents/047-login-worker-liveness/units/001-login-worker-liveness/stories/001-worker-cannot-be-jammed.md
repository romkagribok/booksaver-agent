---
id: 001-worker-cannot-be-jammed
unit: 001-login-worker-liveness
intent: 047-login-worker-liveness
status: in-progress
priority: must
created: "2026-12-03T00:46:09Z"
assigned_bolt: 127-login-worker-liveness
implemented: false
---

# Story: US-297 A half-sent request cannot jam the login worker

## User Story

**As** the owner
**I want** the login worker to drop control requests that stall
**So that** code in the login browser cannot stop the worker from recycling by holding a request open

## Acceptance Criteria

- [ ] **Given** a connection that sends half a request and stops, **When** another request arrives, **Then** the worker answers it within 10 seconds.
- [ ] **Given** a worker process, **When** `GET /health` is asked, **Then** it answers with the boot identifier chosen at start and whether it holds an attempt, and nothing else.
- [ ] **Given** two worker processes, **When** each is asked, **Then** their identifiers differ.
- [ ] **Given** the real container on the home server, **When** a stalled connection is held open from inside, **Then** `/health` still answers.

## Technical Notes

- `timeout = 5` on the request handler class sets the socket timeout; `http.server` already closes
  the connection when it fires.
- The identifier comes from `secrets.token_hex(8)` at process start.

## Dependencies

### Requires
- None

### Enables
- US-298
