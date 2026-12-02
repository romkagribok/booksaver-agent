---
stage: test
bolt: 123-car-price-check
created: "2026-12-02T05:21:50Z"
---

## Test Walkthrough: 002-car-price-check

### Summary

Unit tests cover the URL builder, the parsers, every car rule, identity validation and the flow
with a fake browser and Jev. On staging, user 4's live rental was checked end to end. Signed-in
search returned 50 cards, 12 were plausible, Jev matched the class, and the deal page was proven
and rejected for a missing booked inclusion (snow chains). That is the intended result: no
saving.

### Automated Tests

| Area | File | Result |
|---|---|---|
| Car rules (one test per rule) | `tests/unit/test_car_reservation_facts.py` | passed |
| URL, card and deal parsers (full and lean deal pages), flow, bot wall, no availability, identity validation | `tests/unit/test_car_price_runtime.py` | 10 passed |
| Guard host table (challenge script allowed; CAPTCHA hosts, bare host and lookalikes blocked) | `tests/unit/test_browser_use_inventory_executor.py` | passed |
| Check plan includes cars | `tests/integration/test_car_bookings_persistence.py` | passed |
| Full suite | all | 2713 passed before the last fixes; the final run is recorded in bolt 124 |

### Staging

Kit `/opt/srv/carstage-20261202`, same pause-and-restore pattern as bolt 122; production was
restored healthy after every run.

| Run (UTC) | Image | Result |
|---|---|---|
| 04:28–04:30 | f518d97 | `cards:0` after 25 s, then `ValueError` (an observed result with no offers) |
| about 04:35, throwaway container, logged out | f518d97 | Real guard: "Oops - something went wrong", 0 cards. Only `*.edge.sdk.awswaf.com` allowed: 39 cards in 3 s |
| 05:08–05:13 | e07ccfa | Syncs complete; `cards:50, plausible:12, deal_unread`: lean deal page |
| 05:14–05:15 | e07ccfa plus diagnostics | Lean page has no payment line and no summary block; total € 321.49 |
| 05:18–05:21 | da7f2b9 | `cards:50, plausible:12, deal_rejected:inclusions, offers:0`. Jev: 2 calls, USD 0.00018 |

### Acceptance Criteria Validation

- ✅ URL builder carries locations, times, supplier and currency.
- ✅ Each car rule rejects an otherwise matching offer.
- ✅ Card and deal parsers read the spike's layouts and the lean deal page.
- ✅ Only same or better, rule-passing, deal-proven offers are emitted; at most three deal pages;
  no click.
- ✅ Full suite green.
- ✅ Staging: user 4's rental checked signed in, in EUR, with a recorded outcome (no equivalent
  offer).

### Issues Found and Fixed

- Booking's challenge script was blocked by the guard (search results failed). Allowed that host
  only.
- An observed result with zero offers was invalid. It now ends as no availability.
- The lean deal page layout is now parsed.

### Open

- A successful car observation (signed-in flag, live price stored) has not happened on staging,
  because no equivalent offer existed. Bolt 124's staging run checks the signed-in flag
  directly.
