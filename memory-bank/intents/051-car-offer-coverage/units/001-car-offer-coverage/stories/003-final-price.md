---
id: 003-final-price
unit: 001-car-offer-coverage
intent: 051-car-offer-coverage
status: complete
priority: must
assigned_bolt: 132-car-offer-coverage
implemented: true
created: "2026-12-17T15:07:27Z"
updated: "2026-12-17T15:20:58Z"
---

# US-310 — Verify discounted totals

## User story

As a traveler, I want to compare the provider’s explicit net quote so that I can assess the available rental options accurately.

## Acceptance criteria

- [x] A visible discount is counted once and an explicit EUR equivalent can accompany a USD charge.
- [x] Conflicting, incomplete or USD-only amounts for a EUR booking fail closed.

## Dependencies

FR-3, intent 044 and ADR-070. Verify with local fixtures in bolt 132.
