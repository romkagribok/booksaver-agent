---
id: 001-stable-price
unit: 001-car-deal-price
intent: 053-car-deal-price
status: complete
priority: must
assigned_bolt: 134-car-deal-price
implemented: true
updated: "2026-12-21T01:28:20Z"
created: "2026-12-21T01:28:20Z"
---

# US-322 — Verify stable car deal totals

As a traveler I want reliable final prices before I act on a quote.

## Acceptance criteria

- [x] Reject clipped, conflicting, foreign-only and unstable prices.
- [x] Wait for two complete matching readings without expanding any limit.
- [x] Preserve reward arithmetic, explicit equivalents, refundability and terminal routing.

FR-1, bolt 134.
