---
id: 004-alternative-alerts
unit: 001-car-offer-coverage
intent: 051-car-offer-coverage
status: complete
priority: must
assigned_bolt: 132-car-offer-coverage
implemented: true
created: "2026-12-17T15:07:27Z"
updated: "2026-12-17T15:20:58Z"
---

# US-311 — Separate terminal alerts from savings

## User story

As a traveler, I want to see every qualifying option with price context so that I can assess the available rental options accurately.

## Acceptance criteria

- [x] Send all distinct alternatives at or above the threshold even with a cheaper strict offer or no strict offer.
- [x] Only the strict offer enters savings. Show both locations, quote source and possible checkout differences to the owner.

## Dependencies

FR-4, intent 044 and ADR-070. Verify with local fixtures in bolt 132.
