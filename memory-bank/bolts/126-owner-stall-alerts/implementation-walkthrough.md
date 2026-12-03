---
stage: implement
bolt: 126-owner-stall-alerts
created: "2026-12-03T00:55:33Z"
---

## Implementation Walkthrough: 001-owner-stall-alerts

### Summary

Each stall or recovery notice delivered to a user who is not the owner is now followed by one
content-free line to `[telegram_bot].owner_chat_id`.

### Structure Overview

The existing stall loop in the daemon gains a small `tell_owner` helper; message text lives in the
domain next to the user messages; the admin label moved to the domain so the daemon does not import
the Telegram package.

### Completed Work

- [x] `src/booksaver/domain/monitoring_stall.py`: `owner_stall_message`, `owner_recovery_message`.
- [x] `src/booksaver/domain/user.py`: `user_label` (moved from `admin_commands._user_label`, unchanged).
- [x] `src/booksaver/infrastructure/telegram/admin_commands.py`: imports `user_label`.
- [x] `src/booksaver/daemon/check_coordinator.py`: `_report_monitoring_stalls` sends the owner line
  after the user notice and its record change, in its own try; skipped for the owner's own
  reservations and when no owner chat is configured.

### Key Decisions

- **Dedup through the user record**: no new table or schema version.
- **No retry of a failed owner line**: logged; noted as a `shortcut:` in code.

### Deviations from Plan

The label helper moved to `domain/user.py` instead of being made public in `admin_commands.py`,
to keep the daemon free of Telegram package imports.

### Dependencies Added

None.

### Developer Notes

Plain `python3` on this machine imports `booksaver` from another worktree; tests ran with `PYTHONPATH=src`.
