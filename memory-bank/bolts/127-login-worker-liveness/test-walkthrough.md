---
stage: test
bolt: 127-login-worker-liveness
created: "2026-12-03T01:02:02Z"
---

## Test Report: 001-login-worker-liveness

### Summary

- **Tests**: 2745 passed, 1 skipped (full suite); `ruff check` and `mypy` clean, changed files
  formatted. 13 test cases are new: 8 in `test_login_worker.py`, 2 runner cases and 2 alert
  tests in `test_remote_browser_runner.py`, plus the handler-timeout assertion.
- **Coverage**: not measured; the project gate has no coverage threshold.
- **Integration**: two probes against a throwaway worker container with production's hardening
  flags on the home server (image `booksaver-agent:liveness-test-e14766a`, internal network
  `lp-net`). Production was not touched; containers, network and image removed afterwards.

### Test Files

- [x] `tests/unit/test_login_worker.py` - a half-sent request is dropped and `/health` answers within 10 s, and the stalled `/end` never takes effect; `/health` returns only the boot identifier and `busy`, which turns true on an attempt; two workers differ; `confirm_recycled` is true for any answer with a new identifier, busy or not, and false for silence, the same identifier, or an answer without one; `health()` is `None` for an unreachable worker
- [x] `tests/unit/test_remote_browser_runner.py` - the runner returns its result and then calls `on_worker_stuck` only when the worker did not recycle, checking against the health read before the attempt; the alert sends one message per 30 minutes with the restart command and survives a Telegram failure

### Acceptance Criteria Validation

- ✅ **US-297 stalled request**: unit test; home-server probe 1 (`/health` answered in 5.0 s with a half-sent `/end` held open from inside the container, the worker closed that connection, `RestartCount` stayed 0)
- ✅ **US-297 boot identifier**: unit tests; probe identifiers changed on every restart
- ✅ **US-298 recycled worker, no alert**: unit test; probe 2 step 3 (`confirm_recycled` true in 2 s with a new identifier)
- ✅ **US-298 stuck worker alerts**: unit tests; probe 2 (attempt started, container paused, `end()` then the runner's real recycle check: `ALERT CALLBACK FIRED` after 101 s)
- ✅ **US-298 rate limit**: unit test
- ✅ **US-298 no delay**: the runner test gets its result before the callback; the check runs on a daemon thread

### Issues Found

- The first probe timed the second `/health` call, after the client's readiness loop had already
  waited out the stall, so it read 0.0 s. Re-run with the stall and the timed call in one process
  inside the container: 5.0 s.
- Codex review on PR #147 (P2): requiring an idle answer would flag a healthy worker already
  serving the next login, because the browser gate opens before the background check sees the
  restart. Fixed: a new boot identifier alone confirms the recycle; tests cover a busy new process.
