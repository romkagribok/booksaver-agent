---
intent: 046-owner-stall-alerts
phase: inception
status: construction
created: "2026-12-03T00:49:24Z"
updated: "2026-12-03T00:49:24Z"
---

# Requirements: The owner hears when another user's monitoring stalls

## Intent Overview

GitHub issue #5 asked for user and operator alerts on check failures. On 2026-12-02 the owner closed
it ("just close the issue ... and implement the proposed alert fix") after a review showed:

- users already get a stall notice after 24 hours without a verified price (checks failing, sync
  failing, or facts unconfirmed), and a recovery notice, deduplicated in `monitoring_stall_notices`
  (schema v22, `_report_monitoring_stalls`);
- sign-in problems already send reconnect notices; the daemon's liveness goes to healthchecks.io;
- the owner is told nothing when an invited user's monitoring stalls. A Jev or Booking.com failure
  that only hits other users' reservations stays in the logs.

## Business Goals

| Goal | Success Metric | Priority |
|------|----------------|----------|
| The owner learns of another user's stalled monitoring | Every stall and recovery notice sent to a non-owner user is followed by one owner message | Must |
| No new privacy exposure | The owner message names the user as `/admin users` does and the reason, never the property or booking | Must |

## Functional Requirements

### FR-1: Owner stall notice
- **Description**: When a stall notice is delivered to a user who is not the owner, the owner's Telegram chat (`[telegram_bot].owner_chat_id`) gets one message naming that user and the stall reason.
- **Acceptance Criteria**: Sent once per user stall notice; never for the owner's own reservations; never when no owner chat is configured.
- **Priority**: Must

### FR-2: Owner recovery notice
- **Description**: When a recovery notice is delivered to a non-owner user, the owner gets one message that monitoring for that user recovered.
- **Acceptance Criteria**: Same routing rules as FR-1.
- **Priority**: Must

## Non-Functional Requirements

- **Privacy**: no property name, booking id, reservation id or Telegram numeric id in the owner message (same label as `/admin users`).
- **Reliability**: an owner send failure is logged and never stops, repeats or blocks the user's notice.
- **Scope**: no schema change; deduplication is the existing user stall record.

## Non-goals

- Aggregating notices across users or a rate-based incident model (few users; per-notice messages stay readable).
- Retrying a failed owner send (the user path's delivery record decides; shortcut noted in code).
- Owner alerts for failures shorter than the 24-hour stall window.

## Assumptions

| Assumption | Risk if Invalid | Mitigation |
|------------|-----------------|------------|
| Few users, few reservations each | Owner gets many messages during an outage | Aggregate later if it happens |

## Open Questions

None.
