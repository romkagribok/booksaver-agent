---
stage: implement
bolt: 123-car-price-check
created: "2026-12-02T05:21:50Z"
---

## Implementation Walkthrough: 002-car-price-check

### Summary

A car booking's price check now runs a signed-in phone search for the booked rental in its
currency. Code parses the cards, Jev compares each plausible same-supplier car class with the
booked one, and up to three deal pages prove the exact total and terms against the car rules.
Everything after the browser step is the hotel pipeline unchanged.

### Structure Overview

- **Branch point:** `LocalJevPriceRuntime.execute` branches to `_execute_car` after the shared
  authentication probe. The guard, the action meter, the Jev ledger and the session refresh stay
  shared.
- **Car runtime:** `car_price_runtime` holds the URL builder, the card and deal parsers, the Jev
  class question and the flow.
- **Equivalence:** the car rules are a pure domain function.
- **Validation:** the trusted query carries the car facts, and identity validation has a car
  branch.

### Completed Work

- [x] `src/booksaver/domain/car_rental.py`: `CarOffer` and `car_offer_rejections` (ADR-070).
- [x] `src/booksaver/domain/browser_executor.py`:
  - `TrustedPriceQuery.car_facts`; occupancy is optional only for cars;
  - car branch in `query_identity_rejection` (supplier and dates from the search URL).
- [x] `src/booksaver/application/browser_executor.py`: builds the car query from
  `Booking.car_facts`.
- [x] `src/booksaver/infrastructure/browser/price_entry.py`: hotel URL builders refuse a query
  without occupancy.
- [x] `src/booksaver/infrastructure/browser/car_price_runtime.py`:
  - search URL (coordinates, local times, supplier filter, `prefcurrency`);
  - page reader script;
  - card and deal parsers;
  - Jev class comparison;
  - the flow; an empty result is no availability.
- [x] `src/booksaver/infrastructure/browser/jev_price_executor.py`: `_execute_car`, with guarded
  same-tab GETs and the page reader.
- [x] `src/booksaver/infrastructure/browser/browser_use_runtime.py`: the network guard allows
  Booking's silent-challenge script host (`*.edge.sdk.awswaf.com`) only. CAPTCHA hosts stay
  blocked (ADR-069 amended).
- [x] `src/booksaver/monitor/user_limits.py`, `src/booksaver/daemon/check_coordinator.py`:
  cars are no longer skipped by scheduled or immediate checks.

### Key Decisions

- **Reuse after the browser step:** emitting only rule-passing, deal-proven offers with Jev's
  `room_match` lets `validate_price_observation`, `select_offer` and `detect_savings` work
  unchanged.
- **Deal links opened directly:** deal links are signed GET URLs, opened directly with no return
  to the search. That gives three deal pages within the action and time limits.
- **No currency picker:** `prefcurrency` is Booking's own currency selection.

### Deviations from Plan

- "Continue" and "Add extras" were not added to the click guard: the car runtime never clicks,
  and adding "Continue" could block hotel cookie banners.
- The charge-currency note is parsed (`DealPage.charge_currency`) but not yet shown; bolt 124
  renders alerts.
- The supplier-filter fallback (unfiltered search) was not built. If the filter returns nothing,
  the result is no availability (shortcut).

### Dependencies Added

None.
