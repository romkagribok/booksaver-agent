---
stage: implement
bolt: 127-login-worker-liveness
created: "2026-12-03T01:02:02Z"
---

## Implementation Walkthrough: 001-login-worker-liveness

### Summary

The login worker now drops a control request that stalls for 5 seconds and says which process it
is on `GET /health`. After each attempt the daemon checks, in the background, that the worker
came back as a new process, and messages the owner when it did not.

### Structure Overview

All changes sit in the three modules intent 043 added or changed. The worker and its client gain
the health endpoint and the recycle check, the runner calls them around each remote attempt, and
the runtime builds the owner alert from the Telegram client it already holds.

### Completed Work

- [x] `src/booksaver/infrastructure/remote_auth/login_worker.py` - `CONTROL_REQUEST_TIMEOUT = 5` as the handler's socket timeout; boot identifier and `busy` on `_Worker`; `GET /health`; client `health()` and `confirm_recycled(before, timeout=90, interval=2)`
- [x] `src/booksaver/infrastructure/remote_auth/browser_runner.py` - optional `on_worker_stuck`; reads `health()` before `start()`; after `end()` starts a daemon thread that calls the callback when the worker did not recycle
- [x] `src/booksaver/infrastructure/remote_auth/runtime.py` - `worker_stuck_alert`: logs every case, sends the owner at most one message per 30 minutes, swallows Telegram errors; wired only in remote mode with an owner chat configured

### Key Decisions

- **Timeout, not threads**: the single-threaded loop stays; a stalled request costs 5 s and the watchdog bounds the rest (ADR-071).
- **New process, not idle**: the check needs only a different boot identifier, so a frozen-then-resumed worker that never exited still alerts, and a recycled worker already serving the next login does not (Codex review, PR #147).
- **Background thread**: the check runs after the result is decided, so users wait for nothing.

### Deviations from Plan

None.

### Dependencies Added

None.

### Developer Notes

`/health` is unauthenticated, as are the other control routes; the private network is the
boundary (ADR-067). Human stage checkpoints were skipped under the owner's standing waiver.
