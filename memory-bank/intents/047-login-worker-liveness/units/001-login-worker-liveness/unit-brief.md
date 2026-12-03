---
unit: 001-login-worker-liveness
intent: 047-login-worker-liveness
phase: inception
status: stories-defined
unit_type: backend
default_bolt_type: simple-construction-bolt
created: "2026-12-03T00:46:09Z"
updated: "2026-12-03T00:46:09Z"
---

# Unit Brief: Login worker liveness

## Purpose

Make sure a half-sent request cannot jam the login worker, and that the owner hears about a
worker that did not recycle after an attempt.

## Scope

### In Scope
- `login_worker.py`: request timeout, boot identifier, `GET /health`, and client methods
  `health()` and `confirm_recycled()`.
- `browser_runner.py`: after ending a worker attempt, a background recycle check that calls an
  `on_worker_stuck` callback.
- `runtime.py`: the callback logs and sends a rate-limited Telegram message to the owner.
- ADR-071, a runbook section, closing issue #6 and opening the follow-up issue.

### Out of Scope
- The non-goals in `requirements.md`.

## Assigned Requirements

| FR | Requirement | Priority |
|----|-------------|----------|
| FR-1 | Control requests time out | Must |
| FR-2 | The worker reports which boot it is | Must |
| FR-3 | The daemon checks the worker recycled and alerts the owner | Must |
| FR-4 | Records and the issue | Must |

## Stories

| Story | Title | Priority | Bolt |
|-------|-------|----------|------|
| US-297 | A half-sent request cannot jam the login worker | Must | 127-login-worker-liveness |
| US-298 | The owner is told when the login worker did not recycle | Must | 127-login-worker-liveness |

## Story Summary

- **Total Stories**: 2
- **Must Have**: 2
- **Should Have**: 0
- **Could Have**: 0

## Success Criteria

- [ ] In production, the worker answers `/health` while a stalled connection is held open.
- [ ] The probe with a paused worker fires the alert callback; the recycled case does not.
