---
stage: test
bolt: 126-owner-stall-alerts
created: "2026-12-03T00:55:33Z"
---

## Test Walkthrough: 001-owner-stall-alerts

### Test Summary

| Area | Tests | Result |
|------|-------|--------|
| Owner message text | 4 (parametrized stall reasons + recovery) in `tests/unit/test_monitoring_stall.py` | Pass |
| Coordinator routing | 4 in `tests/unit/daemon/test_check_coordinator.py` | Pass |
| Full suite | 2742 passed, 1 skipped | Pass |
| ruff check, mypy | clean | Pass |

### Acceptance Criteria Coverage

- [x] Invited user's stall → one owner line with label and reason (`test_the_owner_hears_of_an_invited_users_stall_and_recovery_once_each`).
- [x] Recovery → one owner recovery line (same test, repeated runs send nothing more).
- [x] Owner's own stall → no extra line (`test_the_owner_gets_no_extra_line_for_their_own_stall`).
- [x] No owner chat → nothing else sent (`test_no_owner_line_without_an_owner_chat`).
- [x] Owner send raises → stall still recorded, user not re-notified (`test_a_failed_owner_line_neither_repeats_nor_blocks_the_users_notice`).
- [x] No property, booking id or Telegram numeric id in owner lines (asserted in the first test).

### Issues Found

The fixture's reservation stalls with `sync_failing`; the test asserts that cause.
