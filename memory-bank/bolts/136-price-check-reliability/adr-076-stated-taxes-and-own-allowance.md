---
id: ADR-076
status: accepted
created: "2026-12-25T02:18:24Z"
bolt: 136-price-check-reliability
---

# ADR-076 — Add stated taxes and give each price check its own allowance

## Context

Booking.com now shows some hotel prices without tax and lists what is missing. BookSaver
compared only prices that state they include everything, so those hotels never had a price.
Separately, one allowance of 40 actions and 480 seconds covered the sync and every price check
of a batch, so an account with seven reservations always starved the last one.

An investigation on 2026-12-21 found the same cause and suggested using Booking.com's own final
breakdown. On 2026-12-25 a live rate page was searched for one, in its text, attributes and
embedded data. It had none; the breakdown appears only after "Reserve", which is out of bounds.
The page served the home server as a visitor from the United States.

## Decision

1. A price counts as all-in when the card states it is, or when the card lists every excluded
   charge and code can calculate each one exactly. Jev only says that charges are excluded and
   where; it never supplies a number. At most one VAT or tax percentage, applied to the shown price, plus
   fixed charges in the booked currency per person per night, per night or per stay. Everything
   else fails closed, including several rooms and per-person charges with children.
2. Each price check starts with its own 15 actions and 180 seconds. The batch keeps one spending
   cap, and the daily check and Jev caps are unchanged.

## Tradeoffs

Booking.com rounds shown prices to whole units, so a calculated total can differ from the
checkout total by about one unit. The five-unit minimum saving absorbs that. A batch can now
last up to 300 seconds plus 180 per booking; it still stops between bookings on shutdown, and
other users' slots wait within their one-hour grace.
