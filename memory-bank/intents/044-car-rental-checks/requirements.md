---
intent: 044-car-rental-checks
phase: inception
status: construction
created: "2026-12-02T02:47:58Z"
updated: "2026-12-02T02:47:58Z"
---

# Requirements: Booking.com car rentals are monitored like hotels

## Intent Overview

GitHub issue #1. BookSaver monitors refundable Booking.com hotel reservations. Users also rent cars
through Booking.com (`cars.booking.com`), and those prices fall too. This intent adds upcoming,
free-cancellation car rentals to the same pipeline as hotels:

- account sync finds them;
- they are stored as bookings;
- scheduled signed-in checks look for the same rental from the same supplier for less;
- Jev selects and code proves;
- the user is told to review it in Booking.com.

It supersedes US-016 ("Support non-hotel product types"). It also lifts intent 019's rule that
non-hotel products stay out of scope, for car rentals only.

### Spike evidence

All of it is from the home server, 2026-12-01, using the production browser stack on cloned state.

- **Bot check.** Car pages load signed in once the saved session's login-time `aws-waf-token`
  cookie is not replayed. With the cookie, every `cars.booking.com` document is "Human
  Verification".
- **Signed-in prices are lower.** For the same LAX car, $247 logged out against $206 signed in
  ("16% discount applied").
- **Search deep link.** `search-results?coordinates=lat,lon&dropCoordinates=…` with day and time
  parts, driver age and `prefcurrency` deep-links to results. `filterCriteria_supplier=` filters
  them.
- **Phone layout.** Every result card is a same-tab link to `/package/deal/<token>`. The deal page
  shows the exact total, "Free cancellation up to 48 hours before pick-up", the included cover and
  deposit, and a "Continue" button.
- **Trips-page data.** `mytrips.html` embeds an Apollo `CarReservation`:
  - start and end with offset, status, price and currency;
  - supplier, car class and name;
  - pick-up and drop-off city with coordinates;
  - `bookingUrl` to `cars.booking.com/my-booking/<id>`.
- **Reservation page** (`/my-booking/<id>`):
  - booking number, model "or similar", transmission, doors, seats;
  - depot and desk type ("Milan Malpensa Airport / On Airport - Desk in Terminal");
  - inclusions ("Price includes Snow Chains"), "Supplied by Budget", times;
  - price breakdown (charge minus "Booking reward" = total), "Pay now";
  - "Full refund if you cancel before: Monday, January 25, 2027 · 3:59 PM".
- **Live reservation.** User 4 has one: Budget, Premium, Alfa Romeo Stelvio, Malpensa, 27 Jan to
  1 Feb 2027, EUR 281.95.

## Business Goals

| Goal | Success Metric | Priority |
|------|----------------|----------|
| Car rentals are found and monitored without user action | User 4's Malpensa rental is stored and checked three times a day | Must |
| A cheaper equivalent rental is reported | A same-supplier offer at least 5 cheaper, matching every rule, alerts the owner of the booking | Must |
| Hotels are unaffected | Hotel sync, checks and alerts behave as before (full test suite plus a production read-back) | Must |

---

## Functional Requirements

### FR-1: Car pages load signed in
- **Description**: The browser does not replay the saved session's `aws-waf-token` cookie, which
  was minted in a different browser at login. Booking's own silent challenge then runs fresh. Its
  SDK host is allowed by the network guard only if the challenge fails without it. CAPTCHA hosts
  stay blocked. A "Human Verification" page is never solved; it ends the run as a provider
  failure.
- **Acceptance Criteria**:
  - With user 4's session, `cars.booking.com/my-booking/<id>`, the car search and a deal page load
    signed in (no "Sign in" control, signed-in discounts shown).
  - Hotel sync and checks still pass on staging with the same change.
- **Priority**: Must
- **Related Stories**: US-286

### FR-2: A car rental is a booking
- **Description**: The `bookings` table holds hotels and cars: `product_type` allows `car`.
  - Hotel-only columns are required only for hotels.
  - Cars have their own columns: pick-up and drop-off depot (name, coordinates, desk type),
    pick-up and drop-off local date-time with offset, supplier, car class, model, transmission,
    inclusions and payment timing.
  - A car's refund deadline is stored like a hotel's free-cancellation date.
  - The tables linked to a booking (checks, savings, Jev runs, comparisons) work unchanged.
- **Amendment (2026-12-02T03:25:00Z, bolt 122 plan)**: car-only facts are one JSON column
  (`car_facts`), valid JSON and required for cars, NULL for hotels, and validated by the
  `CarFacts` domain type. The generic columns carry supplier, reservation URL, local dates, car
  class, total and refund deadline (ADR-068). Same-day rentals are not monitored (shortcut).
- **Acceptance Criteria**:
  - Migration to the next schema version keeps every existing row and constraint for hotels.
  - A car row cannot be saved without its car facts.
  - A hotel row cannot be saved without its hotel facts.
- **Priority**: Must
- **Related Stories**: US-287

### FR-3: Account sync reads car rentals
- **Description**: A trip card for a confirmed car rental (already classified `other_active`) is
  no longer only counted.
  - Code reads its facts from the trip page's Apollo `CarReservation`.
  - The sync opens its reservation page, same tab, through the existing guarded navigation.
  - Code reads booking number, depot and desk type, transmission, inclusions, payment timing and
    the price breakdown.
  - Jev reads the refund deadline from the page's refund lines (asked twice, 0.8), and code parses
    and checks it, as for hotel refund terms.
  - Driver name, e-mail, phone, address and flight number are never sent to Jev or logged.
- **Amendment (2026-12-02T03:25:00Z, bolt 122 plan)**: the car page states the deadline in a
  fixed line ("Full refund if you cancel before: <date> · <time>"), so code parses it and Jev is
  not asked.
- **Acceptance Criteria**:
  - User 4's rental is stored with the facts listed in the spike evidence, total EUR 281.95.
  - Cancelled car rentals and rentals that disappear from a complete sync are handled like hotels
    (ADR-028/049).
  - The trip count proof is unchanged.
- **Priority**: Must
- **Related Stories**: US-288

### FR-4: Which car rentals are monitored
- **Description**: A car rental is eligible when all of these hold:
  - it is confirmed;
  - pick-up is in the future;
  - its refund deadline is in the future;
  - every car fact in FR-2 was read.

  Otherwise it is archived with a reason, like an ineligible hotel.
- **Acceptance Criteria**:
  - A rental past its refund deadline stops being checked.
  - A rental with no readable deadline is not monitored and shows the reason in `/bookings`.
- **Priority**: Must
- **Related Stories**: US-288

### FR-5: The search opens at the booked rental
- **Description**: A price check opens the signed-in phone search. The search URL comes from the
  stored facts:
  - pick-up and drop-off coordinates and names;
  - local dates and times;
  - driver age (30 unless the reservation page shows another age band);
  - supplier filter;
  - `prefcurrency` set to the booking's currency.

  No form is typed.
- **Acceptance Criteria**:
  - For user 4's rental the search lists Budget cars at Malpensa for 27 Jan 22:00 to 1 Feb 18:30.
  - A one-way rental gets a different drop-off.
  - An unsupported location shows "no results" and ends as "no comparable offer", not an error.
- **Priority**: Must
- **Related Stories**: US-290

### FR-6: Prices are compared in the booking's currency
- **Description**: The owner's rule for all of BookSaver: search in the currency the booking was
  made in.
  - When the page shows another currency, the check uses the page's currency picker to switch to
    the booked currency where Booking offers it.
  - A price that cannot be shown in the booked currency is not compared. The check ends as
    "currency unavailable", as for hotels (intent 038).
  - When Booking marks the booked-currency total as approximate because it would charge another
    currency, the comparison uses that total, and the alert says which currency Booking would
    charge.
- **Acceptance Criteria**:
  - User 4's EUR rental is checked in EUR.
  - An offer only priced in USD is never compared with it.
  - The alert for an approximate total names the charge currency.
- **Priority**: Must
- **Related Stories**: US-290, US-293

### FR-7: Jev selects the matching cars; code proves the price
- **Description**:
  - Code splits the results into cards: class, model, transmission, seats, mileage, depot, desk
    type, inclusions, payment timing, free cancellation, supplier and rounded price.
  - Jev answers, for each same-supplier card, whether its car is the same class as the booked car,
    better, or neither (asked twice, 0.8), as for hotel rooms (ADR-065).
  - For candidates under the booked total, the check opens the deal page in the same tab. Code
    reads the exact total, the "Free cancellation" line, mileage and inclusions, then returns.
  - "Continue", "Add extras", reserve, pay and cancel controls are never clicked.
- **Acceptance Criteria**:
  - The proven price is the deal page's "Total", never the card's rounded price.
  - A card whose deal page lacks a free-cancellation line is not a saving.
  - One tab throughout.
- **Priority**: Must
- **Related Stories**: US-291

### FR-8: Car equivalence rules
- **Description**: An offer is equivalent only when every rule holds:
  - same supplier;
  - same pick-up and drop-off depot and desk type;
  - same pick-up and drop-off date and time;
  - same transmission;
  - car class the same or better (FR-7);
  - mileage no worse;
  - every booked inclusion present;
  - free cancellation;
  - same payment timing (pay now or pay at pick-up);
  - same currency (FR-6).

  The cheapest equivalent offer is selected. The existing minimum saving (5, intent 039) applies.
- **Acceptance Criteria**: Each rule has a unit test that rejects an otherwise cheaper offer.
- **Priority**: Must
- **Related Stories**: US-292

### FR-9: Car savings alert
- **Description**: The alert names:
  - the supplier, the booked class and model, and the offered class and model (and whether it is
    better);
  - depot, dates and times;
  - what the user paid, the live total and the saving;
  - "Checked as: signed in".

  It ends "Review and make any changes directly in Booking.com". It carries no deal link.
  Re-alerts follow the hotel behaviour (every check, no de-duplication).
- **Acceptance Criteria**: A rendered car alert contains no hotel words (room, meals, guests) and
  no URL.
- **Priority**: Must
- **Related Stories**: US-293

### FR-10: Bot commands, CLI and notices show cars
- **Description**: These name the car (supplier, class, depot, dates) instead of a property:
  - `/bookings`, `/savings`, `/checks`, `/checknow`;
  - monitoring-stall notices;
  - the CLI `bookings list` and `checks list`.
- **Acceptance Criteria**: Each surface renders user 4's rental without hotel fields or errors.
- **Priority**: Must
- **Related Stories**: US-289, US-294

### FR-11: Rollout
- **Description**: Enabled for every active user in one release; no feature flag (owner decision
  2026-12-01, users are the owner's friends).
- **Acceptance Criteria**: After deploy, the next scheduled sync of user 4 stores the rental and
  its next check runs.
- **Priority**: Must
- **Related Stories**: US-288, US-290

---

## Non-Functional Requirements

### Cost and limits
| Requirement | Metric | Target |
|-------------|--------|--------|
| Jev spend | USD per user per day | Within the existing 0.25 cap, shared with hotels |
| Checks | Per user per day | Within the existing 150 cap; a car counts as one booking |
| Check duration | Per car check | ≤ 180 s and ≤ 15 actions, as hotels |

### Security and privacy
| Requirement | Standard | Notes |
|-------------|----------|-------|
| Navigation | Existing guard | Booking hosts only (plus the WAF SDK host only if FR-1 proves it is needed); one tab; unsafe labels include "Continue" and "Add extras" |
| Data to TypeSafe | Existing redaction | Driver name, e-mail, phone, address and flight number never sent |
| Storage | Existing encryption | Session cookies stay encrypted; no new personal fields stored beyond FR-2 |

### Reliability
| Requirement | Metric | Target |
|-------------|--------|--------|
| Fail closed | Unknown page, CAPTCHA, missing fact | No saving and no stored fact; reason recorded |
| Hotel regression | Test suite and staging sync | Unchanged results |

---

## Constraints

### Technical Constraints
- Jev selects, code proves (ADR-060/064/065); no model fallback (ADR-062).
- Reuse: `GroupedInventoryReader`, guarded navigation, `MeteredJevDecider`, `parse_money`,
  `select_offer`, `detect_savings`, the spend ledger, schedule and limits.
- Phone layout (Pixel 7 profile), as hotels.

### Business Constraints
- Owner decisions 2026-12-01:
  - signed-in checks required;
  - search by coordinates;
  - same supplier;
  - one `bookings` table;
  - alert says review in Booking, with no link;
  - all users at once;
  - currency as FR-6.
- Standing waiver for human checkpoints (CLAUDE.local.md point 4). The Codex merge gate applies.

---

## Assumptions

| Assumption | Risk if Invalid | Mitigation |
|------------|-----------------|------------|
| Coordinates reproduce the booked depot | Search lands at another depot | Depot and desk type must match (FR-8); mismatch means no saving |
| Driver age 30 matches most bookings | Young or senior driver fees differ | Read the age band from the reservation page when shown; else 30 |
| The supplier filter value is the displayed supplier name | Filter returns nothing | Fall back to unfiltered results and filter cards in code |

---

## Open Questions

| Question | Owner | Due Date | Resolution |
|----------|-------|----------|------------|
| Is the WAF SDK host needed once the token is not replayed? | Engineering | Bolt 123 | Reservation pages: no. Search results: yes (0 cards blocked, 39 allowed); `*.edge.sdk.awswaf.com` allowed, CAPTCHA hosts blocked |
| Does the currency picker change the charge currency, or only the display? | Engineering | Bolt 123 | Staging test on user 4's rental |
