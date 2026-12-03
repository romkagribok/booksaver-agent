---
stage: test
bolt: 125-reliable-mobile-paste
created: "2026-12-03T00:30:02Z"
---

## Test Report: 001-reliable-mobile-paste

### Summary

- **Tests**: 2734 passed, 1 skipped (full suite, `pytest -p no:randomly`); `ruff check` and `mypy` clean. One new test.
- **Coverage**: not measured; the project gate has no coverage threshold.
- **Integration**: the home-server probe (throwaway container from `arm64-a7b133f`, production's
  read-only, capability and 1.5 CPU limits, no network) sending the viewer's VNC key events.

### Test Files

- [x] `tests/unit/test_remote_auth_gateway.py` - `test_bootstrap_paces_paste_for_code_boxes_and_never_drops_it_silently`

### Integration Probe (home server, 2026-12-03)

| Key gap | Focus advance | Code boxes, 6 characters | Plain field, 20 characters |
|---------|---------------|--------------------------|----------------------------|
| 50 ms (before) | 30 ms | 10/10 | 20/20 |
| 50 ms (before) | 45 ms | 6/10 | - |
| 50 ms (before) | 60 / 100 ms | 0/10 | - |
| 150 ms (after) | 60 / 100 / 130 ms | 10/10 each | 10/10 each |

The viewer script was also checked with `node --check`.

### Acceptance Criteria Validation

- ✅ **150 ms pacing**: page assertion.
- ✅ **Code boxes at 100 ms receive every character**: probe.
- ✅ **Paste while reconnecting says nothing was pasted**: page assertions on the three paths and the guard.
- ✅ **Interrupted paste reported on reconnect**: page assertions.
- ✅ **No message after the attempt ended or was cancelled**: guard assertion.
- ⏳ **Owner's real paste arrives whole**: operations read-back.

### Issues Found

- None.

### Notes

- The page messages are checked as strings, like the rest of the viewer page; no browser test drives the reconnect.
