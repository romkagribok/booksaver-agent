---
id: 004-lasting-problems
unit: 001-price-check-reliability
intent: 055-price-check-reliability
status: ready
priority: must
assigned_bolt: 136-price-check-reliability
implemented: false
created: "2026-12-25T02:18:24Z"
updated: "2026-12-25T02:18:24Z"
---

# US-339 — Alert only on lasting problems

As a traveler, I want to hear about a problem only when it lasts, in words that are true.

## Acceptance criteria

- [ ] No alert before both 24 hours and three failed scheduled attempts since the last conclusive result.
- [ ] No availability and no matching offer never alert and restart the count.
- [ ] Checks that ran without a verified price are not described as "isn't being checked".
