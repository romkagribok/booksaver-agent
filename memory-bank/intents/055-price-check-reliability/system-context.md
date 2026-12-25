---
intent: 055-price-check-reliability
created: "2026-12-25T02:18:24Z"
---

# System context

The scheduler starts one batch per user: a reservation sync, then one price check per booking.
Booking.com pages are untrusted input. Jev classifies the text; code does all arithmetic.
SQLite records each attempt, and Telegram carries lasting problems to the user and, without
reservation details, to the owner. No boundary, credential or data flow changes.
