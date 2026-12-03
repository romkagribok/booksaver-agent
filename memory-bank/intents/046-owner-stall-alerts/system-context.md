---
intent: 046-owner-stall-alerts
phase: inception
status: draft
created: "2026-12-03T00:49:24Z"
updated: "2026-12-03T00:49:24Z"
---

# The owner hears when another user's monitoring stalls - System Context

## System Overview

After each scheduled slot, `CheckCoordinator._report_monitoring_stalls` evaluates the user's
monitored reservations and sends stall or recovery notices through `TelegramNotifier`. This intent
adds a second, best-effort send of a content-free line to the owner's chat.

## Actors

- **Invited user**: already receives the stall and recovery notices.
- **Owner** (operator): receives the new owner line about other users.

## Context Diagram

```text
scheduled slot -> _report_monitoring_stalls -> user chat (existing notice)
                                            -> owner chat (new line, non-owner users only)
```

## External Integrations

- Telegram Bot API (existing `TelegramNotifier`).

## Constraints

- Admin privacy boundary: the owner sees user labels and aggregates, never another user's bookings.
