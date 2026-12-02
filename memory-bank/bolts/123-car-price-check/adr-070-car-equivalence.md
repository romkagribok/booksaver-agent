---
id: ADR-070
status: accepted
created: 2026-12-02T05:21:50Z
bolt: 123-car-price-check
---

# ADR-070: A cheaper car rental counts only from the same supplier, desk, times and terms

## Context

Hotel equivalence (same property, dates, room, guests, meals) does not fit cars. The owner chose
the same supplier, and accepted engineering's rules for the rest (2026-12-01). The reservation
page states supplier, depot and desk, local times, transmission, inclusions and payment timing,
but not mileage.

## Decision

An offer is equivalent only when every rule holds.

**From code** (`car_offer_rejections`, applied to each deal page):
- same supplier;
- same pick-up and drop-off depot name;
- same shuttle-or-terminal desk type;
- same local pick-up and drop-off date and time;
- same transmission;
- unlimited mileage;
- every booked inclusion present;
- free cancellation;
- same payment timing. An unlabelled offer is paid now, because Booking labels pay-at-pick-up.

**From Jev:** car class the same or better, asked twice with agreement at 0.8 (as ADR-065).

**From the existing gates:** price and currency (`select_offer`, `detect_savings`, minimum
saving 5).

**How the check runs:**
1. The search is a signed-in phone search. Its URL carries the booked coordinates, times,
   supplier filter and currency (`prefcurrency`).
2. Cards are parsed by code, and card-level rules run before Jev is asked.
3. At most three deal pages are opened by their own links in the same tab; nothing is clicked.

When no rental passes, the check reports no availability.

## Consequences

- No saving from a different supplier, depot or desk, or from a rental missing a booked extra.
- A booking with limited mileage is compared only with unlimited offers (fail closed).
- About two Jev calls per car check; the deal pages cost no model calls.

## Alternatives

- **Any supplier:** more savings, but cover and deposits differ. Rejected by the owner.
- **Jev reading deal pages:** code reads the fixed labels exactly.
