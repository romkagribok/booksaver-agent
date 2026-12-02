---
stage: plan
bolt: 123-car-price-check
created: "2026-12-02T04:19:49Z"
---

## Implementation Plan: 002-car-price-check

### Objective

Price-check each monitored car rental with a signed-in phone search, in the booking's currency.
Jev picks the same or better car class, the deal page proves the exact price, and the car
equivalence rules (ADR-070) decide which offers count. Everything after the browser step is
reused unchanged:
- `validate_price_observation`;
- `_agentic_check_result`;
- `select_offer`;
- `detect_savings` (minimum saving of 5).

### Deliverables

- **Query** (US-290):
  - `TrustedPriceQuery` gains `car_facts` (`CarFacts | None`), and occupancy becomes optional
    when car facts are present.
  - `OwnerBoundAgenticPriceCheck` builds a car query from `Booking.car_facts`.
  - `query_identity_rejection` has a car branch: search dates and times as booked, signed in,
    booked currency.
  - The check plan and `/checknow` stop skipping cars.
- **Search URL** (US-290): `car_search_url(facts, currency)` builds
  `cars.booking.com/search-results` from:
  - `coordinates` / `dropCoordinates` and `locationName` / `dropLocationName`;
  - local day and time parts;
  - `driversAge=30`;
  - `filterCriteria_supplier`;
  - `prefcurrency` = the booked currency;
  - `preflang=en-us`.
- **Domain rules** (US-292, ADR-070):
  - `CarOffer` (what a card and its deal page show);
  - `car_offer_rejections(booked, offer)`, which returns every failed rule: supplier, depot
    name, desk type (when shown on both), pick-up and drop-off times, transmission, mileage not
    worse, booked inclusions present, free cancellation, payment timing.
- **Runtime** (US-291): a car branch in `LocalJevPriceRuntime.execute`, after the existing
  authentication probe. It:
  1. opens the search URL in the same tab and waits for cards;
  2. treats a "Human Verification" page as a bot wall;
  3. parses every `/package/deal/` card by code;
  4. keeps same-supplier cards that pass the card-level rules;
  5. asks Jev twice (0.8) whether each remaining car class is the same as, better than, or
     neither compared with the booked class, as for hotel rooms;
  6. opens the deal page in the same tab for up to 3 cheapest same-or-better cards priced below
     the booked total;
  7. reads the exact "Total", the free-cancellation line, mileage and inclusions, and applies
     the full rules;
  8. reopens the search URL between deal pages.

  Each passing deal becomes an `ObservedOffer`: class and model label, explicit all-in total,
  explicit refundable with its line, and `room_match` from Jev.
- **Guard** (US-291): "Continue" and "Add extras" join the unsafe click labels. The runtime
  never clicks anyway; it navigates only to the search URL and to deal hrefs read from the page.
- **Currency** (US-290): `prefcurrency` is Booking's own currency selection, so no picker is
  clicked. Cards or totals in another currency end as currency mismatch. A deal page that says
  "You'll pay in XXX" is carried on the offer as the charge currency, so the bolt 124 alert can
  name it.

### Amendments

- **FR-6:** "switch currency on the page" is realised through the `prefcurrency` URL parameter,
  which sets the same selection as the picker; no picker click.
- **FR-7:** at most three deal pages per check, to stay within 15 actions and 180 seconds.

### Dependencies

- Bolt 122: car bookings and `CarFacts`.
- Existing `MeteredJevDecider`, `choice_question`, `parse_money`, the guard and the session host.

### Technical Approach

- Domain rules and the URL builder are pure functions with unit tests.
- The runtime is a separate module (`car_price_runtime.py`), called from the existing runtime
  so that the session, guard, meters and Jev ledger are shared.
- Staging uses user 4's live rental: a check runs on cloned state and is read back in check
  history: success with a price or no equivalent offer, never an error. A synthetic cheaper
  fixture proves a saving in tests.

### Acceptance Criteria

- [ ] The URL builder produces the booked locations, times, supplier and currency; tests.
- [ ] Each car rule rejects an otherwise cheaper offer; tests.
- [ ] Card and deal parsers read the spike's phone layout; tests.
- [ ] The runtime emits only same or better, rule-passing, deal-proven offers, with at most three
      deal pages and no click; tests with a fake session.
- [ ] Hotels are unchanged: full suite green.
- [ ] Staging: user 4's rental is checked signed in, in EUR, and gets a recorded outcome.
