---
id: 002-prove-selected-refund-terms
unit: 001-jev-reservation-facts
intent: 029-jev-reservation-facts
status: complete
priority: must
created: "2026-11-03T19:24:37Z"
assigned_bolt: 097-jev-reservation-facts
implemented: true
---

# US-241: Prove Jev-selected refund terms

## User story

As a BookSaver user, I want refund terms read from wording code does not know, so that refundable stays are monitored and non-refundable ones are not.

## Assigned requirement

FR-1, FR-3, FR-5.

## Acceptance criteria

- [ ] Given the captured Kalipè schedule, when Jev picks the full-refund sentence, then the stay is refundable with deadline 2027-01-23. Descoped 2026-12-03 (intent 048 close-out): superseded by ADR-061 / bolt 098 (Jev became the only reader); original criterion not applicable.
- [ ] Given the captured AIRINN Nov 10 wording, when Jev picks it, then the stay is non-refundable. Descoped 2026-12-03 (intent 048 close-out): superseded by ADR-061 / bolt 098 (Jev became the only reader); original criterion not applicable.
- [ ] Given a picked sentence without a full-refund or free-cancellation phrase, without a parseable date, or with a date after check-in, when proven, then refund terms stay unknown. Descoped 2026-12-03 (intent 048 close-out): superseded by ADR-061 / bolt 098 (Jev became the only reader); original criterion not applicable.

## Out of scope

Partial-refund amounts.
