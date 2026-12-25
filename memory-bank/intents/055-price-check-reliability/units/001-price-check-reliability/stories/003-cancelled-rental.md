---
id: 003-cancelled-rental
unit: 001-price-check-reliability
intent: 055-price-check-reliability
status: complete
priority: must
assigned_bolt: 136-price-check-reliability
implemented: true
created: "2026-12-25T02:18:24Z"
updated: "2026-12-25T02:18:24Z"
---

# US-338 — Recognise a cancelled car rental

As a traveler who replaced a rental, I want the old one dropped.

## Acceptance criteria

- [x] The current cancelled page retires the rental when Booking.com's status and the cancellation sentence agree.
- [x] A confirmed page is never read as cancelled.
- [x] A live replay completes the sync.
