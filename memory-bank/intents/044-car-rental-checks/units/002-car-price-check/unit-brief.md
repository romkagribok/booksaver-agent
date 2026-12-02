---
unit: 002-car-price-check
intent: 044-car-rental-checks
phase: inception
status: stories-defined
unit_type: backend
default_bolt_type: simple-construction-bolt
created: "2026-12-02T02:47:58Z"
updated: "2026-12-02T02:47:58Z"
---

# Unit Brief: Car price check

## Purpose and scope

Run a signed-in car search for each monitored car rental, let Jev pick matching cars, prove each candidate's price on its deal page, and decide a saving with car equivalence rules.

## Assigned requirements

FR-5 to FR-8. See ../../requirements.md.

## Key entities and operations

CarSearchQuery, CarOfferCard, ProvenCarOffer, car equivalence policy, car price runtime beside `LocalJevPriceRuntime`.

## Technical constraints

Jev selects, code proves; reuse metered decider, spend ledger, `parse_money`, `select_offer` core and `detect_savings`; ≤ 180 s and 15 actions per check.

## Success criteria

User 4's rental is checked three times a day in EUR; a fabricated cheaper equivalent fixture raises a saving and each rule rejects its counter-example.

## Story Summary

- **Total Stories**: 3
- **Must Have**: 3

| Story | Title | Bolt |
|---|---|---|
| US-290 | The car search opens at the booked rental in the booked currency | 123-car-price-check |
| US-291 | Jev picks matching cars and code proves the deal price | 123-car-price-check |
| US-292 | Car equivalence rules decide a saving | 123-car-price-check |
