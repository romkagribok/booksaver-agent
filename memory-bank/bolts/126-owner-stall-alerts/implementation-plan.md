---
stage: plan
bolt: 126-owner-stall-alerts
created: "2026-12-03T00:50:58Z"
---

## Implementation Plan: 001-owner-stall-alerts

### Objective

The owner gets one content-free line for each stall or recovery notice delivered to another user (US-296).

### Deliverables

- `domain/monitoring_stall.py`: `owner_stall_message(label, reason)` and `owner_recovery_message(label)`.
- `admin_commands.py`: `_user_label` renamed `user_label` so the coordinator uses the same label as `/admin users`.
- `check_coordinator.py`: `_report_monitoring_stalls` sends the owner line after each delivered
  non-owner user notice and its record change, inside its own try so a failure is only logged.
- Tests in `tests/unit/test_monitoring_stall.py` and `tests/unit/daemon/test_check_coordinator.py`.

### Dependencies

- None.

### Technical Approach

Reuse `TelegramNotifier` with `[telegram_bot].owner_chat_id`. Deduplication is the user's stall
record: the owner line is sent only when that record is written or deleted. No schema change.

### Acceptance Criteria

- [ ] All six US-296 criteria covered by unit tests.
