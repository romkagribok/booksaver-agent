---
id: 003-bound-and-surface-assisted-syncs
unit: 001-jev-reservation-facts
intent: 029-jev-reservation-facts
status: complete
priority: must
created: "2026-11-03T19:24:37Z"
assigned_bolt: 097-jev-reservation-facts
implemented: true
---

# US-242: Keep assisted syncs bounded and visible

## User story

As the owner, I want assisted syncs capped and unreadable stays reported, so that cost stays small and nothing is silently unmonitored.

## Assigned requirement

FR-6, FR-7, FR-8.

## Acceptance criteria

- [x] Given the Jev daily cap reached, when syncing, then Jev is not asked and facts stay unknown. Evidence: daily cap shipped in bolt 097 (release 2938b8f), kept by bolt 098 / release d0424de.
- [ ] Given a page, when synced, then at most one question set is sent for it. Descoped 2026-12-03 (intent 048 close-out): superseded by ADR-061 / bolt 098 (Jev became the only reader); original criterion not applicable.
- [x] Given an upcoming reservation unmonitored for 24 hours only because its total or refund terms are unknown, when a scheduled run ends, then its user gets one stall message; a non-refundable one never does. Evidence: stall message for unmonitored stays, release 2938b8f.
- [x] Given a sync, when it runs, then its limit is 300 seconds. Evidence: sync limit 300 s (job limit 480 s), release 2938b8f.
- [ ] Given the owner's dad's account on staging, when synced, then the four refundable stays become eligible. Met in part (3 of 4 eligible on staging; Kalipè filled in one replay, not the next; monitored after d0424de). Descoped 2026-12-03 (intent 048 close-out): superseded by ADR-061 / bolt 098 (Jev became the only reader).

## Out of scope

Jev for navigation.
