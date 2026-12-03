---
stage: plan
bolt: 127-login-worker-liveness
created: "2026-12-03T00:47:40Z"
---

## Implementation Plan: 001-login-worker-liveness

### Objective

A stalled control request cannot block the login worker, and a worker that did not recycle after
an attempt produces one Telegram message to the owner (US-297, US-298).

### Deliverables

- `login_worker.py`:
  - `timeout = 5` on the request handler.
  - A boot identifier (`secrets.token_hex(8)`) chosen at worker start.
  - `GET /health` returning `{"boot", "busy"}`.
  - Client `health()` (5 s timeout, `None` when unreachable) and `confirm_recycled(before,
    timeout=90)`, which polls every 2 s for an idle answer with a different identifier.
- `browser_runner.py`: an optional `on_worker_stuck` callback. The runner reads `health()`
  before `start()` and, after `end()`, starts a daemon thread that calls the callback when
  `confirm_recycled` fails.
- `runtime.py`: the callback logs a warning and sends the owner a Telegram message, at most one
  per 30 minutes.
- Tests in `test_login_worker.py` and `test_remote_browser_runner.py`; a home-server probe with a
  stalled connection and a paused worker.
- ADR-071 and an alert section in `memory-bank/operations/home-server-runbook.md`.

### Dependencies

- None new. The existing `TelegramBotClient.send_message` and `telegram_bot.owner_chat_id`.

### Technical Approach

`http.server` closes the connection when the handler's socket timeout fires, so the
single-threaded loop goes on. The recycle check runs only in remote mode, from a background thread,
after the result is already decided, so it cannot delay users.

### Acceptance Criteria

- [ ] The US-297 and US-298 criteria covered by tests pass; `ruff`, `mypy` and the full suite are clean.
- [ ] The home-server probe shows the worker answering while a stalled connection is open, and the
  callback firing for a paused worker.
