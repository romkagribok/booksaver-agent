---
unit: 001-total-in-booking-currency
intent: 038-booking-currency
created: "2026-11-10T13:26:27Z"
last_updated: "2026-12-19T21:17:49Z"
---

# Construction Log: 001-total-in-booking-currency

## Original Plan

**From Inception**: 1 bolt planned
**Planned Date**: 2026-11-10

| Bolt ID | Stories | Type |
|---------|---------|------|
| 111-total-in-booking-currency | US-263 | simple-construction-bolt |

## Replanning History

| Date | Action | Change | Reason | Approved |
|------|--------|--------|--------|----------|
| 2026-11-10 | redesign | Jev currency question replaced by the amount-only rule | Staging: Jev chose EUR for two USD bookings | Engineering, under the standing waiver |

## Current Bolt Structure

| Bolt ID | Stories | Status | Changed |
|---------|---------|--------|---------|
| 111-total-in-booking-currency | US-263 | ✅ complete | 2026-11-10T23:58:44Z |

## Execution History

| Date | Bolt | Event | Details |
|------|------|-------|---------|
| 2026-11-10T13:26:27Z | 111-total-in-booking-currency | started | Owner request; human checkpoints skipped under the standing waiver (CLAUDE.local.md point 4) |
| 2026-11-10T13:39:23Z | 111-total-in-booking-currency | redesigned | Staged replay 13:31Z: Jev answered EUR for Ayres and Park Plaza; amount-only rule instead |
| 2026-11-10T13:52:31Z | 111-total-in-booking-currency | tested | Offline 5 pages x3 correct; staged sync: Ayres USD 147.78 and checked in USD; others unchanged |
| 2026-11-10T23:58:44Z | 111-total-in-booking-currency | completed | Production read-back 2026-11-10 18:54Z recorded in the release record; closed with bolt-complete.cjs |

## US-263 maintenance verification

2026-12-19T21:17:49Z — One owner-authorized Jev sync ran with the updated hotel reader on a
disposable database and session copy. The source was mounted read-only and notifications were
disabled. All five confirmations explicitly included taxes and fees. Each fresh Jev total,
saved reservation and active monitoring baseline matched the amount and EUR currency printed
on the “In property currency” line. No separate booking-currency label was observed. Four
totals were missing before the replay and none were missing afterward.

The replay used the inventory reader from before PR #161 added UUID trip support. It reported
incomplete account coverage with seven observations and no failure code. This verifies the
five positive hotel observations only. Production data and the deployed hotel reader stayed
unchanged.
