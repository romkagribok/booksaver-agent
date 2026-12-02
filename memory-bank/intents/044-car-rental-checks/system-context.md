---
intent: 044-car-rental-checks
phase: inception
status: context-defined
created: "2026-12-02T02:47:58Z"
updated: "2026-12-02T02:47:58Z"
---

# System Context

## System Overview

Cars follow the hotel pipeline stage by stage. Each new piece sits beside its hotel counterpart:

- **Sync:** `GroupedInventoryReader` opens car reservation pages.
- **Storage:** `bookings` gains `product_type='car'`.
- **Price check:** a car price runtime sits beside `LocalJevPriceRuntime`.
- **Equivalence:** car rules sit beside `evaluate_equivalence`.
- **Alert:** a car renderer sits beside `render_alert`.

The scheduler, limits, spend ledger, session lease, network guard and notifier are shared and
unchanged, except for the cookie and guard details in FR-1.

## Actors

- **User** (human, Telegram): signs in once through remote auth; receives alerts; uses
  `/bookings`, `/checks`, `/savings` and `/checknow`.
- **Owner** (human, Telegram): the same, plus admin notices.
- **Scheduler** (system): three slots per user per day; each slot syncs, then checks every active
  booking.

## External Systems

| System | Direction | Data | Protocol |
|--------|-----------|------|----------|
| Booking.com `secure.booking.com/mytrips.html` | Inbound | Trip cards; Apollo `CarReservation` facts | HTTPS, headless Chromium |
| Booking.com `cars.booking.com/my-booking/<id>` | Inbound | Reservation details, price breakdown, refund deadline | HTTPS, same tab |
| Booking.com `cars.booking.com/search-results`, `/package/deal/<token>` | Inbound | Result cards; exact deal total and terms | HTTPS, same tab |
| AWS WAF (Booking's) | Both | Silent challenge token only; CAPTCHA never solved | HTTPS |
| TypeSafe System One (Jev) | Outbound | Redacted card and refund text; choice questions | HTTPS |
| Telegram | Outbound | Alerts and command replies | Bot API |

## Data Flows

### Inbound
- Car facts from Apollo JSON and page text, parsed by code. Only the refund deadline and the class
  comparison come from Jev, and code checks both.

### Outbound
- Jev receives only redacted lines: no driver name, e-mail, phone, address or flight number.
- Telegram alerts contain no URL.

## Context Diagram

```text
Scheduler -> sync: mytrips (Apollo CarReservation) -> my-booking page -> bookings(product_type=car)
          -> check: search-results(coords, supplier, currency) -> cards -> Jev class match
                    -> deal page (exact total, free cancellation) -> car equivalence -> saving -> Telegram
```
